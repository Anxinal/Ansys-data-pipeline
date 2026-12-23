"""Run in VS Code to generate Bz, |J| and Z for every target in to_test.txt."""
from pathlib import Path
from AnsysSession.AllFieldsSettings import prepare
from AnsysSession.AllFieldsRunner import run


def main():
    options,output = prepare(Path(__file__).resolve().parent)
    return run(options,output)


if __name__ == '__main__':
    raise SystemExit(0 if main()['status'] == 'success' else 1)

#Note: 
#time spent per data is approx 15min, almost the same as the time spent with GUI
#Estimated Time for all data to be generated is 15 min * 151 data = 37.75 hours, to be finished in 2 days(14/11/2026) if run 24/7.
#Please make sure not to terminate the generation process, otherwise the generation needs to be restarted from the beginning.