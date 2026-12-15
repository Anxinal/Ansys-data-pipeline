"""Run in VS Code to generate Bz, |J| and Z for every target in to_test.txt."""
from pathlib import Path
from AnsysSession.AllFieldsSettings import prepare
from AnsysSession.AllFieldsRunner import run


def main():
    options,output = prepare(Path(__file__).resolve().parent)
    return run(options,output)


if __name__ == '__main__':
    raise SystemExit(0 if main()['status'] == 'success' else 1)
