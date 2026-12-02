"""Safety checks for removal of leftover VVCE recorders on Karts activation."""

from unittest.mock import Mock
import ast
from pathlib import Path
from types import SimpleNamespace

# Extract the standalone cleanup helper without importing the Flask runtime.
root = ast.parse((Path(__file__).resolve().parents[1] / 'app.py').read_text())
fn = next(node for node in root.body if isinstance(node, ast.FunctionDef)
          and node.name == '_retire_obsolete_vvce_recorders')
namespace = {'app': SimpleNamespace(logger=Mock())}
exec(compile(ast.Module(body=[fn], type_ignores=[]), 'app.py', 'exec'), namespace)
_retire_obsolete_vvce_recorders = namespace['_retire_obsolete_vvce_recorders']


def test_all_vvce_generations_removed_but_others_left_untouched():
    examples = [
        {'id': 'old-1864', 'name': 'VVCE_V1864:W:session', 'circuit_id': 'RKO'},
        {'id': 'old-1872', 'name': 'VVCE_V1872:W:session', 'circuit_id': 'RKO'},
        {'id': 'session', 'name': 'SESSION_V1796:ABCD', 'circuit_id': 'RKO'},
        {'id': 'kv', 'name': 'KV_TRACK_V1851:W:run', 'circuit_id': 'RKO'},
        {'id': 'lab', 'name': 'Velocity Lab', 'circuit_id': 'RKO'},
    ]
    manager = Mock()
    manager.store.active_recordings.return_value = examples
    count = _retire_obsolete_vvce_recorders(manager)
    assert count == 2
    assert [args.args[0] for args in manager.stop.call_args_list] == ['old-1864', 'old-1872']
    assert [args.args[0] for args in manager.store.request_stop.call_args_list] == ['old-1864', 'old-1872']


def test_circuit_specific_cleanup_does_not_disturb_other_circuits():
    manager = Mock()
    manager.store.active_recordings.return_value = [
        {'id': 'a', 'name': 'VVCE_V1864:W:session', 'circuit_id': 'RKO'},
        {'id': 'b', 'name': 'VVCE_V1864:W:session', 'circuit_id': 'MRK'},
    ]
    assert _retire_obsolete_vvce_recorders(manager, 'MRK') == 1
    manager.stop.assert_called_once_with('b')

# V1892: exercise the actual start/stop endpoint functions in isolation, using
# their AST so Flask need not be imported in the lightweight CI environment.
import json
from threading import RLock


def _kv_routes():
    tree = ast.parse((Path(__file__).resolve().parents[1] / 'app.py').read_text())
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ('velocity_start_kv_tracking', 'velocity_stop_kv_tracking')]
    for node in functions:
        node.decorator_list = []
    namespace = {'__builtins__': __builtins__}
    exec(compile(ast.Module(body=functions, type_ignores=[]), 'app.py', 'exec'), namespace)
    return namespace


def _kv_test_environment(*, with_history=False):
    ns = _kv_routes()
    class Store:
        _lock = RLock()
        def __init__(self):
            self.binding = None
            self.rotated = False
            self.runs = [{'id': 'lab', 'name': 'User Lab', 'circuit_id': 'RKO',
                          'metadata': {'launch_origin': 'lab_manual'}}]
        def active_recordings(self):
            return list(self.runs)
        def _execute(self, sql, params=(), fetchone=False):
            if 'FROM velocity_kv_recorder_bindings WHERE recording_id=?' in sql:
                return ({'workspace_id': 'W', 'run_id': self.binding[1]} if self.binding else None)
            if 'SELECT recording_id FROM velocity_kv_recorder_bindings' in sql:
                if self.binding and self.binding[:2] == tuple(params[:2]):
                    return {'recording_id': self.binding[2]}
                return None
            if 'DELETE FROM velocity_kv_recorder_bindings' in sql:
                self.binding = None
                return None
            return None
    store = Store()
    manager = SimpleNamespace(store=store, create=Mock(side_effect=AssertionError('Must reuse Lab')), stop=Mock())
    registry = {'KV01': {'bestEver': {'score': 95}}} if with_history else {}
    class Scope:
        def __init__(self, _): pass
        def read(self, workspace, context):
            return {'run_id': 'new' if store.rotated else 'old',
                    'registry': {'registry_json': json.dumps({} if store.rotated else registry)}}
        def rotate(self, workspace, context, expected_run_id):
            assert expected_run_id == ('new' if store.rotated else 'old')
            store.rotated = True
            return ({'run_id': 'new', 'registry': {'updated_at_ms': 1}}, {})
    ns.update({
        '_spotter_registry_run_context': lambda: ('W', {'circuit_id': 'RKO'}),
        '_get_recorder_manager': lambda: manager,
        '_spotter_persistent_store': lambda: store,
        '_retire_obsolete_vvce_recorders': lambda *args: 0,
        'KartScoringScope': Scope,
        '_kv_bound_recorder': lambda s, w, run, circuit: next(
            (r for r in store.runs if store.binding == (w, run, r['id'])), None),
        '_kv_bind_recorder': lambda s, w, run, circuit, rid: setattr(store, 'binding', (w, run, rid)),
        '_kv_active_recorder': lambda s, w, run: None,
        '_kv_server_scored_count': lambda *args: 0,
        'TEAM_DATA_LOCK': RLock(),
        'TEAM_DATA': {},
        '_active_session_for_workspace': lambda *args: None,
        'deepcopy': lambda item: item,
        'json': json,
        'time': __import__('time'),
        'jsonify': lambda **kw: kw,
        'app': SimpleNamespace(logger=Mock()),
    })
    return ns, store, manager


def test_kv_can_bind_existing_manual_lab_without_creating_or_stopping_it():
    ns, store, manager = _kv_test_environment()
    result = ns['velocity_start_kv_tracking']()
    assert result['ok'] is True
    assert result['status'] == 'lab_recorder'
    assert result['recording_id'] == 'lab'
    assert store.binding == ('W', 'old', 'lab')
    manager.create.assert_not_called()
    result = ns['velocity_stop_kv_tracking']()
    assert result['ok'] and result['stopped']
    assert store.binding is None
    assert store.rotated
    manager.stop.assert_not_called()  # Lab continues independently.


def test_kv_legacy_scored_run_rotates_before_binding_existing_lab():
    ns, store, manager = _kv_test_environment(with_history=True)
    result = ns['velocity_start_kv_tracking']()
    assert result['ok'] is True
    assert result['run_id'] == 'new'
    assert store.binding == ('W', 'new', 'lab')
    manager.create.assert_not_called()
