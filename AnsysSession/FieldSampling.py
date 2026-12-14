"""Shared calculator stack, coordinate system and current design variation."""
from contextlib import contextmanager


@contextmanager
def field_calculator(app, expression):
    variation = []
    for name, variable in app.variable_manager.independent_design_variables.items():
        variation += [f'{name}:=', [variable.expression]]
    options = ['NAME:ExportOption', 'IncludePtInOutput:=', True, 'RefCSName:=', 'Global',
               'PtInSI:=', False, 'FieldInRefCS:=', True]
    reporter = app.ofieldsreporter
    reporter.CalcStack('clear')
    try:
        reporter.CopyNamedExprToStack(expression)
        yield reporter, variation, options
    finally:
        reporter.CalcStack('clear')
