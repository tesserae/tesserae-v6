import { useEffect, useRef, useState } from 'react';
import { LANG_NAMES } from '../adminConstants';
import Pagination from '../../common/Pagination';
import {
  fetchAdminRequests, fetchAdminRequest, updateAdminRequest,
  deleteAdminRequest, prepareAdminRequest
} from '../../../utils/api';

const REQUEST_STATUSES = ['pending', 'approved', 'rejected', 'completed'];

// Must match REQUEST_PAGE_SIZES in backend/blueprints/admin.py.
const PAGE_SIZES = [25, 50, 100, 500];

// [label, sort_by, sort_order]; the backend whitelists the same fields.
// 'status' is the long-standing order: work still to do first, finished work last.
const SORT_OPTIONS = {
  status: ['Open work first', 'status', 'asc'],
  newest: ['Newest submitted', 'created_at', 'desc'],
  oldest: ['Oldest submitted', 'created_at', 'asc'],
  edited: ['Recently edited', 'admin_updated_at', 'desc']
};

const STATUS_BADGE = {
  pending: 'bg-amber-100 text-amber-700',
  approved: 'bg-blue-100 text-blue-700',
  rejected: 'bg-red-100 text-red-700',
  completed: 'bg-green-100 text-green-700'
};

// `outcome` is what the api.js request functions return: { ok, status, data }.
const parseApiResponse = (outcome, fallbackMessage) => {
  const { ok, status, data } = outcome;
  if (!ok || data?.error) {
    const error = new Error(data?.error || data?.message || fallbackMessage);
    error.status = status;
    throw error;
  }
  return data;
};

// Hands the browser a file to save (the prepared .tess file or the record entries).
const downloadText = (name, text, type = 'text/plain') => {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
};

export default function RequestsTab({ authHeaders }) {
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [editingRequest, setEditingRequest] = useState(null);
  const [savingRequest, setSavingRequest] = useState(false);
  const [tessPreview, setTessPreview] = useState('');
  // The answer of the prepare step: the .tess file and the record entries for the pull request.
  const [prepared, setPrepared] = useState(null);
  const [query, setQuery] = useState({ page: 1, perPage: 50, status: 'all', hideCompleted: true, sort: 'status' });
  const [list, setList] = useState({ requests: [], total: 0, pages: 0, pending_count: 0 });
  const [listLoading, setListLoading] = useState(true);
  const [listError, setListError] = useState('');
  const [reloadKey, setReloadKey] = useState(0);
  const [openingId, setOpeningId] = useState(null);
  const detailController = useRef(null);
  const { status: statusFilter, hideCompleted } = query;

  const normalizedStatus = (status) => (status || 'pending').toLowerCase();

  // Any filter, sort or size change starts again from page 1.
  const changeQuery = (patch) => setQuery(q => ({ ...q, page: 1, ...patch }));
  const reloadList = () => setReloadKey(k => k + 1);

  useEffect(() => {
    // Aborting on cleanup means a superseded response can never overwrite a newer one.
    const controller = new AbortController();
    const [, sortBy, sortOrder] = SORT_OPTIONS[query.sort];
    const params = new URLSearchParams({
      page: String(query.page),
      per_page: String(query.perPage),
      status: query.status,
      hide_completed: query.hideCompleted ? '1' : '0',
      sort_by: sortBy,
      sort_order: sortOrder
    });
    setListLoading(true);
    setListError('');
    fetchAdminRequests(params, controller.signal)
      .then(res => parseApiResponse(res, 'Failed to load text requests'))
      .then(data => {
        if (controller.signal.aborted) return;
        // Completing or deleting the last row of the last page leaves it empty: step back.
        if (data.requests.length === 0 && query.page > 1 && data.total > 0) {
          setQuery(q => ({ ...q, page: data.pages }));
          return;
        }
        setList(data);
        setListLoading(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        console.error('Failed to load text requests:', err);
        setListError(err.message || 'Failed to load text requests');
        setListLoading(false);
      });
    return () => controller.abort();
  }, [query, reloadKey]);

  useEffect(() => () => detailController.current?.abort(), []);

  const setRequestStatus = async (requestId, status) => {
    try {
      const res = await updateAdminRequest(authHeaders, requestId, { status });
      await parseApiResponse(res, 'Failed to update request status');
      reloadList();
    } catch (err) {
      window.alert(err.message || 'Failed to update request status');
      console.error('Failed to update request status:', err);
    }
  };

  const deleteRequest = async (requestId) => {
    if (!window.confirm('Are you sure you want to delete this text request? This cannot be undone.')) {
      return;
    }
    try {
      const res = await deleteAdminRequest(authHeaders, requestId);
      await parseApiResponse(res, 'Failed to delete text request');
      reloadList();
      setSelectedRequest(null);
    } catch (err) {
      window.alert(err.message || 'Failed to delete request');
      console.error('Failed to delete request:', err);
    }
  };

  // List rows carry no content, so the modal opens only once the full request has
  // arrived -- otherwise saving would send content: '' and wipe the stored text.
  const openRequestDetails = async ({ id }) => {
    detailController.current?.abort();
    const controller = new AbortController();
    detailController.current = controller;
    setOpeningId(id);
    try {
      const res = await fetchAdminRequest(id, controller.signal);
      const request = await parseApiResponse(res, 'Failed to load text request');
      if (controller.signal.aborted) return;
      setSelectedRequest(request);
      setEditingRequest({
        official_author: request.official_author || request.author || '',
        official_work: request.official_work || request.work || '',
        approved_filename: request.approved_filename || request.suggested_filename || '',
        text_date: request.text_date || '',
        status: normalizedStatus(request.status),
        admin_notes: request.admin_notes || '',
        content: request.content || '',
        author_era: request.author_era || '',
        author_year: request.author_year != null ? String(request.author_year) : '',
        e_source: request.e_source || '',
        e_source_url: request.e_source_url || '',
        print_source: request.print_source || '',
        added_by: request.added_by || ''
      });
      updateTessPreview(request.content || '', request.official_author || request.author, request.official_work || request.work);
    } catch (err) {
      if (controller.signal.aborted) return;
      window.alert(err.message || 'Failed to load text request');
      console.error('Failed to load text request:', err);
    } finally {
      if (detailController.current === controller) setOpeningId(null);
    }
  };

  const updateTessPreview = (rawContent, author, work) => {
    if (!rawContent || !author || !work) {
      setTessPreview('');
      return;
    }
    const safeAuthor = author.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9._-]/g, '');
    const safeWork = work.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9._-]/g, '');
    // The same rule as backend/request_bundle.py: blank lines dropped, a line that
    // already carries a tag kept, every other line numbered in sequence.
    const lines = rawContent.split('\n').map(l => l.trim()).filter(Boolean);
    let n = 0;
    const formatted = lines.slice(0, 10).map((line) => {
      if (line.startsWith('<') && line.includes('>')) return line;
      n += 1;
      return `<${safeAuthor}.${safeWork}.${n}> ${line}`;
    });
    if (lines.length > 10) {
      formatted.push(`... and ${lines.length - 10} more lines`);
    }
    setTessPreview(formatted.join('\n'));
  };

  const saveRequestChanges = async () => {
    if (!selectedRequest || !editingRequest) return;
    setSavingRequest(true);
    try {
      const normalize = (v) => (v === null || v === undefined ? '' : String(v));
      const hasChanges = [
        'status',
        'official_author',
        'official_work',
        'approved_filename',
        'text_date',
        'admin_notes',
        'content',
        'author_era',
        'author_year',
        'e_source',
        'e_source_url',
        'print_source',
        'added_by'
      ].some((field) => normalize(editingRequest[field]) !== normalize(selectedRequest[field]));

      if (!hasChanges) {
        setSelectedRequest(null);
        return;
      }

      const res = await updateAdminRequest(authHeaders, selectedRequest.id, editingRequest);
      await parseApiResponse(res, 'Failed to save request changes');
      reloadList();
      setSelectedRequest(null);
    } catch (err) {
      window.alert(err.message || 'Failed to save request changes');
      console.error('Failed to save request changes:', err);
    }
    setSavingRequest(false);
  };

  // Approve: save any edits, then ask the server for the files of the pull request.
  // The server writes nothing; the text goes live through the pull request and the
  // standard procedure (see the explanation at the top of the tab).
  const prepareFiles = async () => {
    if (!selectedRequest || !editingRequest) return;
    setSavingRequest(true);
    let saveCompleted = false;
    try {
      const normalize = (v) => (v === null || v === undefined ? '' : String(v));
      const hasChanges = [
        'status',
        'official_author',
        'official_work',
        'approved_filename',
        'text_date',
        'admin_notes',
        'content',
        'author_era',
        'author_year',
        'e_source',
        'e_source_url',
        'print_source',
        'added_by'
      ].some((field) => normalize(editingRequest[field]) !== normalize(selectedRequest[field]));

      if (hasChanges) {
        const saveRes = await updateAdminRequest(authHeaders, selectedRequest.id, editingRequest);
        await parseApiResponse(saveRes, 'Failed to save request before approval');
        saveCompleted = true;
      }

      const res = await prepareAdminRequest(authHeaders, selectedRequest.id, { content: editingRequest.content });
      const bundle = await parseApiResponse(res, 'Failed to prepare the files for this request');
      setPrepared(bundle);
      reloadList();
      setSelectedRequest(null);
    } catch (err) {
      const message = saveCompleted
        ? `Preparing the files failed after saving edits: ${err.message || 'Unknown error'}`
        : (err.message || 'Failed to prepare the files for this request');
      window.alert(message);
      console.error('Failed to prepare request files:', err);
    } finally {
      setSavingRequest(false);
    }
  };

  const generateFilename = () => {
    if (!editingRequest) return;
    const author = editingRequest.official_author || '';
    const work = editingRequest.official_work || '';
    const safeAuthor = author.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9._-]/g, '');
    const safeWork = work.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9._-]/g, '');
    setEditingRequest(prev => ({ ...prev, approved_filename: `${safeAuthor}.${safeWork}.tess` }));
  };

  return (
    <>
      <div className="space-y-4">
        <details className="border border-gray-200 rounded-lg bg-gray-50 px-4 py-3 text-sm text-gray-700">
          <summary className="cursor-pointer font-medium text-gray-900">How a text gets onto the site</summary>
          <div className="mt-2 space-y-2">
            <p>
              A request made with the Suggest a change form arrives here with the text the requester
              supplied. Approve &amp; prepare files checks the names, numbers the lines, and produces the
              .tess file and the record entries (the credit row, the author&apos;s dates, the provenance
              entry and an empty description) from the fields of this form. It writes nothing to the
              server.
            </p>
            <p>
              From there the project opens a pull request with the text and its records, as Stage B of
              the standard procedure in docs/DATA_OPERATIONS.md describes, and the two files can also be
              downloaded here. After the pull request merges, the procedure runs on the server (the
              lemma cache, the index, the word frequencies, the line vectors, the passage windows and
              their descriptions, the names table, the reuse table, the map and the downloads), and the
              text is live when the coverage check passes, and the request is then marked completed. A
              request marked approved has its files prepared and its pull request open or still to be
              opened. Edits and removals go through pull requests too, so the repository keeps every
              version of every text.
            </p>
            <p>
              Until 3 December 2026 this button wrote the file into the live texts folder and ran four of
              the twenty-eight steps, so the site held texts that the repository did not. That route is
              closed.
            </p>
          </div>
        </details>

        <div className="flex justify-between items-center">
          <h3 className="font-medium text-gray-900">Text Requests</h3>
          <div className="flex items-center gap-3">
            <div className="text-sm text-gray-500">
              {list.pending_count} pending
            </div>
            <div className="flex items-center gap-2">
              <label htmlFor="request-status-filter" className="text-xs text-gray-500 uppercase">Filter</label>
              <select
                id="request-status-filter"
                value={statusFilter}
                onChange={(e) => changeQuery({ status: e.target.value })}
                className="border rounded px-2 py-1 text-sm"
              >
                <option value="all">All</option>
                {REQUEST_STATUSES.map(s => (
                  <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
                ))}
              </select>
            </div>
            <div className="flex items-center gap-2">
              <label htmlFor="request-sort" className="text-xs text-gray-500 uppercase">Sort</label>
              <select
                id="request-sort"
                value={query.sort}
                onChange={(e) => changeQuery({ sort: e.target.value })}
                className="border rounded px-2 py-1 text-sm"
              >
                {Object.entries(SORT_OPTIONS).map(([value, [label]]) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
            </div>
            <label className="flex items-center gap-1.5 text-xs text-gray-500">
              <input
                type="checkbox"
                checked={hideCompleted}
                disabled={statusFilter !== 'all'}
                onChange={e => changeQuery({ hideCompleted: e.target.checked })}
                className="rounded h-3.5 w-3.5 disabled:opacity-40"
              />
              Hide completed
            </label>
          </div>
        </div>

        <Pagination
          currentPage={query.page}
          totalPages={list.pages}
          totalResults={list.total}
          pageSize={query.perPage}
          onPageChange={(page) => setQuery(q => ({ ...q, page }))}
          onPageSizeChange={(perPage) => changeQuery({ perPage })}
          disabled={listLoading}
          idPrefix="requests"
          itemLabel="requests"
          pageSizeOptions={PAGE_SIZES}
        />

        {listError && (
          <div role="alert" className="flex items-center justify-between bg-red-50 border border-red-200 rounded px-3 py-2 text-sm text-red-700">
            <span>{listError}</span>
            <button onClick={reloadList} className="px-2 py-1 text-xs bg-white border border-red-300 rounded hover:bg-red-100">
              Retry
            </button>
          </div>
        )}

        <div className="overflow-x-auto">
          <table aria-busy={listLoading} className={`min-w-full divide-y divide-gray-200 ${listLoading ? 'opacity-60' : ''}`}>
            <thead className="bg-gray-50">
              <tr>
                <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Author</th>
                <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Work</th>
                <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Language</th>
                <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Date Submitted</th>
                <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Last Edit</th>
                <th className="px-3 py-2 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {list.requests.length === 0 ? (
                <tr>
                  <td colSpan="7" className="px-3 py-8 text-center text-sm text-gray-500">
                    {listLoading ? 'Loading text requests...' : listError ? '-' : 'No text requests for this filter'}
                  </td>
                </tr>
              ) : list.requests.map(request => (
                <tr key={request.id} className="hover:bg-gray-50 cursor-pointer" onClick={() => openRequestDetails(request)}>
                  <td className="px-3 py-2 whitespace-nowrap">
                    <span className={`px-2 py-0.5 text-xs rounded ${
                      STATUS_BADGE[normalizedStatus(request.status)] || STATUS_BADGE.pending
                    }`}>
                      {request.status || 'pending'}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-sm text-gray-900">{request.author}</td>
                  <td className="px-3 py-2 text-sm text-gray-900">{request.work}</td>
                  <td className="px-3 py-2 text-sm text-gray-500">{LANG_NAMES[request.language] || request.language}</td>
                  <td className="px-3 py-2 text-sm text-gray-500">
                    {request.created_at ? new Date(request.created_at).toLocaleString() : '-'}
                  </td>
                  <td className="px-3 py-2 text-sm text-gray-500">
                    {request.admin_updated_at ? new Date(request.admin_updated_at).toLocaleString() : '-'}
                  </td>
                  <td className="px-3 py-2 whitespace-nowrap">
                    <div className="flex gap-1">
                      <button
                        onClick={(e) => { e.stopPropagation(); openRequestDetails(request); }}
                        disabled={openingId === request.id}
                        className="px-2 py-1 text-xs bg-blue-100 text-blue-700 rounded hover:bg-blue-200 disabled:opacity-50"
                      >
                        {openingId === request.id ? 'Loading...' : 'Review'}
                      </button>
                      {normalizedStatus(request.status) === 'completed' ? (
                        <button
                          onClick={(e) => { e.stopPropagation(); setRequestStatus(request.id, 'pending'); }}
                          className="px-2 py-1 text-xs bg-gray-100 text-gray-700 rounded hover:bg-gray-200"
                        >
                          Reopen
                        </button>
                      ) : (
                        <button
                          onClick={(e) => { e.stopPropagation(); setRequestStatus(request.id, 'completed'); }}
                          className="px-2 py-1 text-xs bg-green-100 text-green-700 rounded hover:bg-green-200"
                        >
                          Mark complete
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {selectedRequest && editingRequest && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-hidden flex flex-col">
            <div className="px-6 py-4 border-b bg-gray-50 flex justify-between items-center">
              <div>
                <h3 className="text-lg font-semibold text-gray-900">Review Text Request</h3>
                <p className="text-sm text-gray-500">
                  Submitted by {selectedRequest.name || 'Anonymous'}
                  {selectedRequest.email && ` (${selectedRequest.email})`}
                </p>
              </div>
              <button
                onClick={() => setSelectedRequest(null)}
                className="text-gray-500 hover:text-gray-600 text-2xl"
              >
                &times;
              </button>
            </div>

            <div className="p-6 overflow-y-auto flex-1 space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Official Author Name</label>
                  <input
                    type="text"
                    value={editingRequest.official_author}
                    onChange={e => {
                      setEditingRequest(prev => ({ ...prev, official_author: e.target.value }));
                      updateTessPreview(editingRequest.content, e.target.value, editingRequest.official_work);
                    }}
                    className="w-full border rounded px-3 py-2 text-sm"
                    placeholder="e.g., Vergil"
                  />
                  <p className="text-xs text-gray-500 mt-1">Original: {selectedRequest.author}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Official Work Title</label>
                  <input
                    type="text"
                    value={editingRequest.official_work}
                    onChange={e => {
                      setEditingRequest(prev => ({ ...prev, official_work: e.target.value }));
                      updateTessPreview(editingRequest.content, editingRequest.official_author, e.target.value);
                    }}
                    className="w-full border rounded px-3 py-2 text-sm"
                    placeholder="e.g., Aeneid"
                  />
                  <p className="text-xs text-gray-500 mt-1">Original: {selectedRequest.work}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
                  <select
                    value={editingRequest.status}
                    onChange={e => setEditingRequest(prev => ({ ...prev, status: e.target.value }))}
                    className="w-full border rounded px-3 py-2 text-sm"
                  >
                    {REQUEST_STATUSES.map(s => (
                      <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Language</label>
                  <div className="px-3 py-2 bg-gray-100 rounded text-sm">
                    {LANG_NAMES[selectedRequest.language] || selectedRequest.language}
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Era</label>
                  <select
                    value={editingRequest.author_era}
                    onChange={e => setEditingRequest(prev => ({ ...prev, author_era: e.target.value }))}
                    className="w-full border rounded px-3 py-2 text-sm"
                  >
                    <option value="">Select era...</option>
                    <option value="Archaic">Archaic</option>
                    <option value="Classical">Classical</option>
                    <option value="Hellenistic">Hellenistic</option>
                    <option value="Republic">Republic</option>
                    <option value="Augustan">Augustan</option>
                    <option value="Early Imperial">Early Imperial</option>
                    <option value="Later Imperial">Later Imperial</option>
                    <option value="Late Antique">Late Antique</option>
                    <option value="Early Medieval">Early Medieval</option>
                    <option value="Unknown">Unknown</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Year (negative = BCE)</label>
                  <input
                    type="number"
                    value={editingRequest.author_year}
                    onChange={e => setEditingRequest(prev => ({ ...prev, author_year: e.target.value }))}
                    className="w-full border rounded px-3 py-2 text-sm"
                    placeholder="e.g., -19 for 19 BCE"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">.tess Filename</label>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={editingRequest.approved_filename}
                      onChange={e => setEditingRequest(prev => ({ ...prev, approved_filename: e.target.value }))}
                      className="flex-1 border rounded px-3 py-2 text-sm font-mono"
                    />
                    <button
                      onClick={generateFilename}
                      className="px-2 py-1 bg-gray-100 text-gray-600 rounded text-xs hover:bg-gray-200"
                      title="Auto-generate from author/work"
                    >
                      Auto
                    </button>
                  </div>
                </div>
              </div>

              <div className="border border-amber-200 rounded-lg p-4 bg-amber-50">
                <h4 className="text-sm font-semibold text-amber-900 mb-3">Sources Entry (for Sources page)</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">e-Source</label>
                    <select
                      value={editingRequest.e_source}
                      onChange={e => setEditingRequest(prev => ({ ...prev, e_source: e.target.value }))}
                      className="w-full border rounded px-3 py-2 text-sm"
                    >
                      <option value="">Select source...</option>
                      <option value="Perseus">Perseus</option>
                      <option value="The Latin Library">The Latin Library</option>
                      <option value="DigilibLT">DigilibLT</option>
                      <option value="Open Greek and Latin">Open Greek and Latin</option>
                      <option value="MQDQ">MQDQ (Musisque Deoque)</option>
                      <option value="Corpus Scriptorum Latinorum">Corpus Scriptorum Latinorum</option>
                      <option value="Bibliotheca Augustana">Bibliotheca Augustana</option>
                      <option value="Forum Romanum">Forum Romanum</option>
                      <option value="Divus Angelus">Divus Angelus</option>
                      <option value="Moby Shakespeare">Moby Shakespeare</option>
                      <option value="User Submission">User Submission</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">e-Source URL</label>
                    <input
                      type="url"
                      value={editingRequest.e_source_url}
                      onChange={e => setEditingRequest(prev => ({ ...prev, e_source_url: e.target.value }))}
                      className="w-full border rounded px-3 py-2 text-sm"
                      placeholder="https://..."
                    />
                  </div>
                  <div className="md:col-span-2">
                    <label className="block text-xs font-medium text-gray-700 mb-1">Print Source (citation)</label>
                    <input
                      type="text"
                      value={editingRequest.print_source}
                      onChange={e => setEditingRequest(prev => ({ ...prev, print_source: e.target.value }))}
                      className="w-full border rounded px-3 py-2 text-sm"
                      placeholder="e.g., Rudolf Hercher, Erotici Scriptores Graeci, Vol 1. Leipzig: Teubneri, 1858."
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-700 mb-1">Added by</label>
                    <input
                      type="text"
                      value={editingRequest.added_by}
                      onChange={e => setEditingRequest(prev => ({ ...prev, added_by: e.target.value }))}
                      className="w-full border rounded px-3 py-2 text-sm"
                      placeholder="Name of person who added this text"
                    />
                  </div>
                </div>
              </div>

              {selectedRequest.notes && (
                <div className="bg-amber-50 border border-amber-200 rounded p-3">
                  <div className="text-sm font-medium text-amber-800">Submitter Notes</div>
                  <p className="text-sm text-amber-700 mt-1">{selectedRequest.notes}</p>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Admin Notes</label>
                <textarea
                  value={editingRequest.admin_notes}
                  onChange={e => setEditingRequest(prev => ({ ...prev, admin_notes: e.target.value }))}
                  className="w-full border rounded px-3 py-2 text-sm"
                  rows={2}
                  placeholder="Internal notes about this request..."
                />
              </div>

              <div className="border-t pt-4">
                <div className="flex justify-between items-center mb-2">
                  <label className="block text-sm font-medium text-gray-700">Text Content (Raw)</label>
                  <div className="flex items-center gap-3">
                    <button
                      onClick={() => {
                        if (!editingRequest.content || !editingRequest.official_author || !editingRequest.official_work) return;
                        const author = editingRequest.official_author.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9._-]/g, '');
                        const work = editingRequest.official_work.toLowerCase().replace(/\s+/g, '_').replace(/[^a-z0-9._-]/g, '');
                        const lines = editingRequest.content.split('\n').filter(l => l.trim());
                        const formatted = lines.map((line, idx) => {
                          const trimmed = line.trim();
                          if (trimmed.startsWith('<') && trimmed.includes('>')) return trimmed;
                          return `<${author}.${work}.${idx + 1}> ${trimmed}`;
                        }).join('\n');
                        setEditingRequest(prev => ({ ...prev, content: formatted }));
                        updateTessPreview(formatted, editingRequest.official_author, editingRequest.official_work);
                      }}
                      className="px-2 py-1 text-xs bg-red-100 text-red-700 rounded hover:bg-red-200"
                      title="Add .tess tags to each line"
                    >
                      Add .tess Tags
                    </button>
                    <span className="text-xs text-gray-500">
                      {editingRequest.content ? editingRequest.content.split('\n').filter(l => l.trim()).length : 0} lines
                    </span>
                  </div>
                </div>
                <textarea
                  value={editingRequest.content}
                  onChange={e => {
                    setEditingRequest(prev => ({ ...prev, content: e.target.value }));
                    updateTessPreview(e.target.value, editingRequest.official_author, editingRequest.official_work);
                  }}
                  className="w-full border rounded px-3 py-2 text-sm font-mono"
                  rows={8}
                  placeholder="Paste or edit the text content here..."
                />
              </div>

              <div className="bg-gray-900 rounded p-4">
                <div className="flex justify-between items-center mb-2">
                  <span className="text-xs font-medium text-gray-500 uppercase">.tess Preview</span>
                  <span className="text-xs text-gray-500">First 10 lines</span>
                </div>
                <pre className="text-amber-400 text-sm font-mono whitespace-pre-wrap overflow-x-auto">
                  {tessPreview || 'Enter author, work, and content to see preview...'}
                </pre>
              </div>
            </div>

            <div className="px-6 py-4 bg-gray-50 border-t flex justify-between">
              <div className="flex gap-2">
                <button
                  onClick={() => deleteRequest(selectedRequest.id)}
                  disabled={savingRequest}
                  className="px-4 py-2 bg-red-100 text-red-700 rounded hover:bg-red-200 disabled:opacity-50"
                >
                  Delete
                </button>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => setSelectedRequest(null)}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  onClick={saveRequestChanges}
                  disabled={savingRequest}
                  className="px-4 py-2 bg-red-700 text-white rounded hover:bg-red-800 disabled:opacity-50"
                >
                  {savingRequest ? 'Saving...' : 'Save Changes'}
                </button>
                <button
                  onClick={prepareFiles}
                  disabled={savingRequest || !editingRequest.content}
                  className="px-4 py-2 bg-red-800 text-white rounded hover:bg-red-900 disabled:opacity-50"
                  title="Approves the request and prepares the .tess file and record entries for the pull request. Writes nothing to the server."
                >
                  {savingRequest ? 'Preparing...' : 'Approve & prepare files'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {prepared && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-4">
            <h3 className="text-lg font-semibold text-gray-900">Files prepared for the pull request</h3>
            <p className="text-sm text-gray-700">
              {prepared.filename || 'The .tess file'}{prepared.lines ? ` (${prepared.lines} lines)` : ''}. Nothing was
              written to the server. The text goes live through the pull request and the standard procedure,
              and the request is marked approved until then.
            </p>
            {prepared.exists_in_corpus && (
              <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded p-2">
                A file with this name is already in the live texts folder. The pull request would replace it.
              </p>
            )}
            <div className="flex gap-2 flex-wrap">
              <button
                onClick={() => downloadText(prepared.filename || 'text.tess', prepared.tess || '')}
                className="px-3 py-1.5 text-sm bg-red-700 text-white rounded hover:bg-red-800"
              >
                Download the .tess file
              </button>
              <button
                onClick={() => downloadText(`${prepared.text_id || 'text'}.records.json`,
                  JSON.stringify(prepared.records || {}, null, 2), 'application/json')}
                className="px-3 py-1.5 text-sm bg-gray-100 text-gray-800 border border-gray-300 rounded hover:bg-gray-200"
              >
                Download the record entries
              </button>
            </div>
            {prepared.tess && (
              <pre className="text-xs bg-gray-50 border rounded p-3 whitespace-pre-wrap overflow-x-auto">
                {prepared.tess.split('\n').slice(0, 8).join('\n')}
              </pre>
            )}
            {Array.isArray(prepared.next_steps) && prepared.next_steps.length > 0 && (
              <ol className="list-decimal pl-5 text-sm text-gray-700 space-y-1">
                {prepared.next_steps.map((step, i) => <li key={i}>{step}</li>)}
              </ol>
            )}
            <div className="flex justify-end">
              <button
                onClick={() => setPrepared(null)}
                className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded hover:bg-gray-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
