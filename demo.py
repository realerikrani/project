import os

os.environ["PROJECT_DATABASE_PATH"] = "./projects.sqlite"
os.environ["CREDENTIALS_DIRECTORY"] = "./test/demo_keys"

from flask import Flask

from realerikrani.project.app import register_project_with_trusted_system_endpoints

if __name__ == "__main__":
    app = register_project_with_trusted_system_endpoints(Flask("demo"))
    app.run(port=8080, debug=False)
