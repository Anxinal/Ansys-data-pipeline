"""Verify recovery using fresh reads, including interrupted integration tests."""
import json
import traceback


def restore_and_verify(session, job):
    if job is None or not job.restore.state_file.exists():
        return {'restored':True,'changed':False}
    path = job.restore.state_file
    state = json.loads(path.read_text())
    if not state['restored']:
        job.restore.run()
        session.save()
        state = json.loads(path.read_text())
    names, modeled = session.model_objects()
    pins = {name:session.variable_value(name) for name in state['pin_expressions']}
    result = {'restored':state['restored'],
              'model_flags_match':modeled == set(state['model_objects']) and
                  names-modeled == set(state['non_model_objects']),
              'pin_expressions_match':pins == state['pin_expressions'],'pins':pins}
    if not all(result[k] for k in ('restored','model_flags_match','pin_expressions_match')):
        raise RuntimeError(f'Root-design restoration verification failed: {result}')
    return result


def finish_run(session, job, desktop, report, output):
    try:
        if session:
            report['recovery'] = restore_and_verify(session,job)
    except BaseException as error:
        report.update(status='failed',recovery_error=f'{type(error).__name__}: {error}')
        traceback.print_exc()
    finally:
        (output/'result.json').write_text(json.dumps(report,indent=2,default=str))
        print(json.dumps(report,indent=2,default=str),flush=True)
        if desktop:
            desktop.release_desktop(close_projects=False,close_on_exit=False)
