"""Approving a text request prepares the files for its pull request and writes nothing to the server.

backend/request_bundle.py builds the .tess file and the record entries from a
request; the admin route POST /admin/requests/<id>/prepare (and the old address
.../approve) returns them and marks the request approved. Until 3 December 2026
the old route wrote the file into the live texts folder and ran four of the
procedure's steps, with the line numbers wrong whenever the text had blank
lines. These tests cover the numbering, the records, and that the route leaves
the texts folder untouched.
"""
import os
import sys
import types
from contextlib import contextmanager

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from backend import request_bundle  # noqa: E402
from backend.app import app, API_PREFIX  # noqa: E402
from backend.blueprints import admin  # noqa: E402

FIELDS = {
    'author': 'Vida', 'work': 'Christias', 'language': 'la',
    'official_author': 'Marco Girolamo Vida', 'official_work': 'Christias',
    'approved_filename': 'marco_girolamo_vida.christias.tess',
    'author_era': 'Unknown', 'author_year': 1535,
    'e_source': 'MQDQ', 'e_source_url': 'https://example.org/vida', 'print_source': 'Gardner 2009',
    'added_by': 'A reviewer', 'text_date': '', 'notes': '',
}


def test_blank_lines_are_dropped_before_numbering():
    lines = request_bundle.tess_lines('Qui mare, qui terras\n\nIpse ego\n   \nFilius', 'marco_girolamo_vida', 'christias')
    assert lines == [
        '<marco_girolamo_vida.christias.1> Qui mare, qui terras',
        '<marco_girolamo_vida.christias.2> Ipse ego',
        '<marco_girolamo_vida.christias.3> Filius',
    ]


def test_tagged_lines_are_kept_and_untagged_lines_numbered_in_sequence():
    lines = request_bundle.tess_lines('<v. 1.1> arma\nvirumque\n<v. 1.3> cano', 'vergil', 'aeneid')
    assert lines == ['<v. 1.1> arma', '<vergil.aeneid.1> virumque', '<v. 1.3> cano']


def test_bundle_carries_the_file_and_every_record():
    b = request_bundle.build(FIELDS, 'Qui mare\n\nIpse ego\n')
    assert b['filename'] == 'marco_girolamo_vida.christias.tess'
    assert b['text_id'] == 'marco_girolamo_vida.christias'
    assert b['lines'] == 2
    assert b['tess'] == '<marco_girolamo_vida.christias.1> Qui mare\n<marco_girolamo_vida.christias.2> Ipse ego\n'
    rec = b['records']
    assert rec['text_sources'] == {
        'author': 'Marco Girolamo Vida', 'work': 'Christias', 'e_source': 'MQDQ',
        'e_source_url': 'https://example.org/vida', 'print_source': 'Gardner 2009',
        'added_by': 'A reviewer', 'license': '',
    }
    assert rec['author_dates'] == {'la': {'marco_girolamo_vida': {'year': 1535, 'era': 'Unknown', 'note': ''}}}
    prov = rec['text_provenance']['marco_girolamo_vida.christias']
    assert (prov['source'], prov['author'], prov['title'], prov['language']) == ('user_submission', 'Marco Girolamo Vida', 'Christias', 'la')
    assert rec['text_descriptions'] == {'la': {'marco_girolamo_vida.christias': ''}}
    assert 'Stage B' in b['procedure']
    assert any('pull request' in step for step in b['next_steps'])


def test_filename_falls_back_to_author_and_title_and_dates_are_optional():
    fields = dict(FIELDS, approved_filename='', author_era='', author_year=None, official_author='', official_work='')
    b = request_bundle.build(fields, 'una linea')
    assert b['filename'] == 'vida.christias.tess'
    assert b['records']['author_dates'] is None


def test_empty_text_or_missing_names_are_refused():
    with pytest.raises(ValueError):
        request_bundle.build(FIELDS, '\n  \n')
    with pytest.raises(ValueError):
        request_bundle.build(dict(FIELDS, author='', official_author=''), 'una linea')


# ---------------------------------------------------------------- the route

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def sign_in(client, monkeypatch):
    with client.session_transaction() as sess:
        sess['admin_user_id'] = 7
        sess['admin_roles'] = ['ADMIN']
        sess['admin_session_version'] = 1
    user = types.SimpleNamespace(id=7, session_version=1)
    monkeypatch.setattr(admin, 'User', types.SimpleNamespace(query=types.SimpleNamespace(get=lambda _id: user)))


class FakeCursor:
    """Answers the one SELECT with a request row and records every statement."""

    def __init__(self, row):
        self.row = row
        self.statements = []

    def execute(self, sql, params=None):
        self.statements.append((' '.join(sql.split()), params))

    def fetchone(self):
        return self.row


def fake_db(monkeypatch, row):
    cur = FakeCursor(row)

    @contextmanager
    def cursor(commit=True):
        yield cur
    monkeypatch.setattr(admin, 'get_db_cursor', cursor)
    monkeypatch.setattr(admin, 'log_admin_action', lambda *a, **k: None)
    return cur


COLUMNS = ['author', 'work', 'language', 'content', 'official_author', 'official_work',
           'approved_filename', 'author_era', 'author_year', 'e_source', 'e_source_url',
           'print_source', 'added_by', 'text_date', 'notes']


def row_for(**over):
    f = dict(FIELDS, content='Qui mare\n\nIpse ego\n')
    f.update(over)
    return tuple(f.get(c) for c in COLUMNS)


@pytest.mark.parametrize('address', ['prepare', 'approve'])
def test_route_returns_the_files_marks_approved_and_writes_no_file(client, monkeypatch, tmp_path, address):
    sign_in(client, monkeypatch)
    cur = fake_db(monkeypatch, row_for())
    monkeypatch.setattr(admin, '_texts_dir', str(tmp_path))
    before = set(os.listdir(tmp_path))

    res = client.post(f'{API_PREFIX}/admin/requests/11/{address}', json={})
    assert res.status_code == 200, res.get_json()
    body = res.get_json()
    assert body['success'] is True
    assert body['filename'] == 'marco_girolamo_vida.christias.tess'
    assert body['lines'] == 2
    assert body['tess'].startswith('<marco_girolamo_vida.christias.1> Qui mare\n<marco_girolamo_vida.christias.2> Ipse ego')
    assert body['exists_in_corpus'] is False
    assert body['records']['text_sources']['author'] == 'Marco Girolamo Vida'

    assert set(os.listdir(tmp_path)) == before, 'the route must write nothing into the texts folder'
    updates = [s for s, _ in cur.statements if s.startswith('UPDATE text_requests')]
    assert len(updates) == 1 and "status = 'approved'" in updates[0]


def test_route_uses_the_edited_content_and_reports_an_existing_file(client, monkeypatch, tmp_path):
    sign_in(client, monkeypatch)
    fake_db(monkeypatch, row_for())
    monkeypatch.setattr(admin, '_texts_dir', str(tmp_path))
    (tmp_path / 'la').mkdir()
    (tmp_path / 'la' / 'marco_girolamo_vida.christias.tess').write_text('old\n')

    res = client.post(f'{API_PREFIX}/admin/requests/11/prepare', json={'content': 'Nova linea\nAltera'})
    body = res.get_json()
    assert res.status_code == 200, body
    assert body['lines'] == 2 and 'Nova linea' in body['tess']
    assert body['exists_in_corpus'] is True
    assert (tmp_path / 'la' / 'marco_girolamo_vida.christias.tess').read_text() == 'old\n'


def test_route_refuses_an_empty_text_and_an_unknown_request(client, monkeypatch, tmp_path):
    sign_in(client, monkeypatch)
    fake_db(monkeypatch, row_for(content=''))
    monkeypatch.setattr(admin, '_texts_dir', str(tmp_path))
    res = client.post(f'{API_PREFIX}/admin/requests/11/prepare', json={})
    assert res.status_code == 400 and 'content' in res.get_json()['error']

    fake_db(monkeypatch, None)
    res = client.post(f'{API_PREFIX}/admin/requests/999/prepare', json={})
    assert res.status_code == 404


def test_route_needs_an_admin(client, monkeypatch):
    fake_db(monkeypatch, row_for())
    res = client.post(f'{API_PREFIX}/admin/requests/11/prepare', json={})
    assert res.status_code == 401
