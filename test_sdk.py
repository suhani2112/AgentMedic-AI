import asyncio
import tempfile
import os
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from agentmedic import monitor, history, export_runs


class SDK(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp=Path(temp.name)
        self.enterContext(patch.dict(os.environ,AGENTMEDIC_DB=str(self.tmp/'runs.db')))

    def test_default_no_replay(self):
        @monitor
        def send(x):
            raise TimeoutError(x)
        with self.assertRaises(TimeoutError):
            send("sensitive")
        self.assertEqual(history()[0]["attempts"],1)
        self.assertNotIn("sensitive",str(history()))

    def test_invalid_result(self):
        @monitor(read_only=True,verify=lambda x:x>0,fallback=lambda:42)
        def price():
            return -1
        self.assertEqual(price(),42)
        self.assertEqual(history()[0]['outcome'],'recovered')
        path=self.tmp/'sample.json'
        self.assertEqual(export_runs(path),1)
        self.assertEqual(json.loads(path.read_text())['schema'],'agentmedic.v1')

    def test_async(self):
        calls=[]
        @monitor(read_only=True,name='lookup')
        async def lookup():
            calls.append(1)
            if len(calls)==1:
                raise ConnectionError()
            return 'ok'
        self.assertEqual(asyncio.run(lookup()),'ok')
        asyncio.run(lookup())
        self.assertEqual(history('lookup')[0]['prior_incident_rate'],1.0)
        self.assertEqual(history()[1]['attempts'],2)

    def test_permission_stop(self):
        @monitor(read_only=True,fallback=lambda:True)
        def blocked():
            raise PermissionError()
        with self.assertRaises(PermissionError):
            blocked()
        self.assertEqual(history()[0]["attempts"],1)

    def test_learning(self):
        @monitor(read_only=True,fallback=lambda:True)
        def tool():
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            tool()
        self.assertTrue(tool())
        self.assertEqual(history()[0]['action'],'fallback')

    def test_spans(self):
        from unittest.mock import Mock
        tracer = Mock()
        @monitor(tracer=tracer)
        def echo(value):
            return value
        self.assertEqual(echo("private payload"),"private payload")
        attrs=tracer.start_span.call_args.kwargs["attributes"]
        self.assertEqual(attrs["agentmedic.outcome"],"verified")
        self.assertNotIn("private payload",str(attrs))
        tracer.start_span.return_value.end.assert_called_once()
        tracer.start_span.side_effect=RuntimeError()
        self.assertEqual(echo(2),2)
