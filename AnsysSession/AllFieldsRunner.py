"""Run and recover all requested root-selection cases without copying designs."""
import traceback
from .RunRecovery import finish_run


def run(options,output,procedure=None,**procedure_options):
    from ansys.aedt.core import settings
    from .ConfiguredSession import open_configured
    from .Action.SelectAndAnalyseWorkflow.RootAnalysis import RootAnalysis
    from .Action.AnalysisActions.AllFieldsProcedure import AllFieldsProcedure
    from main import j_options

    settings.release_on_exception = False
    settings.enable_global_log_file = settings.enable_local_log_file = False
    settings.enable_file_logs = settings.enable_desktop_logs = False
    desktop,session,job = None,None,None
    report = {'status':'starting','output':str(output),'quantities':['Bz','|J|','Z'],
              'input_file':options.SECTIONS_FILE,'GUI':options.SHOW_DESKTOP}
    print(f'All-fields output: {output}',flush=True)
    try:
        desktop,session = open_configured(options,output)
        report.update(project=session.path,design=session.design)
        job = RootAnalysis(session,options,{**j_options(options),**procedure_options},output/'cases',
                           procedure=procedure or AllFieldsProcedure)
        results = job.run()
        failed_cases = sum(case['status'] == 'failed' for case in results)
        report.update(results=results,failed_cases=failed_cases,
                      status='completed_with_errors' if failed_cases else 'success')
    except BaseException as error:
        report.update(status='failed',error=f'{type(error).__name__}: {error}')
        traceback.print_exc()
    finally:
        finish_run(session,job,desktop,report,output)
    return report
