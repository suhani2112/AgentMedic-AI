"""Publish only runtime files to a dedicated Docker Space."""
import os
from huggingface_hub import HfApi

if __name__ == "__main__":
    hub = HfApi(token=os.environ["HF_TOKEN"])
    space = os.environ["HF_SPACE"]
    hub.create_repo(space, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
    print(hub.upload_folder(repo_id=space, repo_type="space", folder_path=".",
          allow_patterns=["README.md", "Dockerfile", "requirements.txt", "app.py",
                          "engine.py", "model.py", "index.html"]))
