"""Measure sequential public npm metadata calls. No response bodies or user data retained."""
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import tempfile
import time
import httpx
from monitor import Monitor
from package_agent import lookup

PACKAGES = """express react vue lodash chalk axios vite typescript webpack eslint
prettier rollup uuid jquery moment react-dom zod commander semver yargs
debug glob minimist dotenv ws mime cookie cors minimatch postcss
next tailwindcss redux webpack-cli babel-loader socket.io mongoose sharp date-fns rxjs
fastify koa immer ajv joi mocha jest jasmine prettier-plugin-tailwindcss nodemon
esbuild cheerio yaml redis pg mysql2 protobufjs cors-anywhere multer commondir
dayjs react-router-dom next-auth svelte sass less async chalk-template nanoid marked
minipass diff tar ms winston got undici form-data jsonwebtoken prettier-eslint""".split()


def collect(target):
    names = PACKAGES.copy()
    random.Random(42).shuffle(names)
    rows = []
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory() as tmp, httpx.Client() as client:
        monitor = Monitor(str(Path(tmp)/"demo.db"))
        for name in names:
            events = []
            start = time.monotonic()
            try:
                lookup(name, monitor, client, on_result=events.append)
            except (httpx.HTTPError, ConnectionError, TimeoutError, ValueError) as exc:
                if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (401,403,429):
                    break
            event = events[0]
            rows.append(dict(recorded_at=datetime.now(timezone.utc).isoformat(),package=name,
                             latency_ms=round((time.monotonic()-start)*1000), **event))
            target.write_text(json.dumps(rows,indent=2)+'\n')
            time.sleep(.45)


if __name__ == "__main__":
    collect(Path("public_reads.json"))
