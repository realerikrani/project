import os
from pathlib import Path

os.environ["PROJECT_DATABASE_PATH"] = "./projects.sqlite"
os.environ["CREDENTIALS_DIRECTORY"] = str(
    Path(__file__).resolve().parent / "test" / "demo_keys"
)

from flask import Flask

from realerikrani.project import register_project_with_trusted_system_endpoints

if __name__ == "__main__":
    app = register_project_with_trusted_system_endpoints(Flask("demo"))
    app.run(port=8080, debug=False)
