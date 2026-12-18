"""Regression: new Apex GRID must not resurrect stale laps for a non-starter."""
from apex_interpreter import ApexInterpreter
from apex_table import ApexTable
from apex_decoder import ApexCellUpdate
from backend.services.race_state import RaceStateService

SCHEMA = {2: 'rk', 3: 'no', 4: 'dr', 5: 'llp', 8: 'blp', 9: 'tlp'}


def cell(column, value, row=26555):
    return ApexCellUpdate(raw='test', row=row, column=column, code='tn', value=value, meaning='test')


def test_authoritative_grid_clears_surviving_row_old_laps():
    interpreter, table = ApexInterpreter(), ApexTable()
    interpreter.set_schema(SCHEMA)
    for col, val in [(2, '17'), (3, '11'), (4, 'GRÈG LA CHICANNE'),
                     (5, '58.586'), (8, '54.879'), (9, '17')]:
        u = cell(col, val)
        table.apply(u)
        interpreter.apply(u)
    assert interpreter.rows[26555]['laps'] == 17
    table.retain_rows({26555})
    interpreter.retain_rows({26555})
    interpreter.set_schema(SCHEMA)
    for col, val in [(2, ''), (3, '11'), (4, 'GRÈG LA CHICANNE'),
                     (5, ''), (8, ''), (9, '')]:
        u = cell(col, val)
        table.apply(u)
        interpreter.apply(u, initial=True)
    row = interpreter.rows[26555]
    assert (row['laps'], row['last_lap'], row['best_lap']) == (None, None, None)
    state = {'drivers': [{'driver': 'GRÈG LA CHICANNE', 'apex_row': 26555,
                          'pos': 17, 'laps': 17, 'last': '58.586', 'best': '54.879'}]}
    service = RaceStateService(state)
    service.sync_state_from_race({'rows': [row], 'grid_authoritative': True})
    actual = state['drivers'][0]
    assert actual['last'] == '—' and actual['best'] == '—' and actual['laps'] == 0


def test_partial_apex_updates_keep_current_values():
    state = {'drivers': [{'driver': 'GRÈG LA CHICANNE', 'apex_row': 26555,
                          'pos': 17, 'laps': 12, 'last': '56.000', 'best': '54.879'}]}
    service = RaceStateService(state)
    service.sync_state_from_race({'rows': [{'row': 26555, 'name': 'GRÈG LA CHICANNE',
                                           'position': 17, 'kart': 11}], 'grid_authoritative': False})
    actual = state['drivers'][0]
    assert actual['laps'] == 12 and actual['best'] == '54.879'
