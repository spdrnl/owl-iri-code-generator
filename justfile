set dotenv-load

release-patch:
    just clean-artifacts
    uv version --bump patch --bump alpha
    uv build
    uv publish --token $PASSWORD --publish-url https://test.pypi.org/legacy/
    just clean-artifacts

clean-artifacts:
    rm -rf dist/ build/ *.egg-info/