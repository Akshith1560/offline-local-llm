// Document upload page: file input (local processing only) + indexed documents table
// with delete confirmation modal. Offline-local-llm privacy copy preserved.
import React from 'react';
import Input from '../components/Input';
import Button from '../components/Button';
import Table from '../components/Table';
import Card from '../components/Card';
import Modal from '../components/Modal';

const COLUMNS = ['Document', 'Type', 'Size', 'Status', 'Action'];

export default function DocumentUpload() {
  const [filter, setFilter] = React.useState('All');
  const [file, setFile] = React.useState(null);
  const [rows, setRows] = React.useState([
    ['research.pdf', 'PDF', '2.4 MB', 'Indexed', 'Delete'],
    ['manual.docx', 'DOCX', '1.1 MB', 'Indexed', 'Delete'],
    ['notes.txt', 'TXT', '12 KB', 'Pending', 'Delete'],
  ]);
  const visibleRows = rows.filter(row => filter === "All" || row[3] === filter);
  const [deleteModal, setDeleteModal] = React.useState({ open: false, name: '' });

  const handleDelete = (name) => {
    setDeleteModal({ open: true, name });
  };

  const confirmDelete = () => {
    setRows((prev) => prev.filter((r) => r[0] !== deleteModal.name));
    setDeleteModal({ open: false, name: '' });
  };

  return (
    <div className="max-w-[1280px] mx-auto px-[24px] nvidia-section">
      <div className="flex items-center gap-[12px] mb-[24px]">
        <span className="w-[12px] h-[12px] bg-nvidia-green rounded-none"></span>
        <h2 className="text-[20px] font-bold leading-[1.25]">Documents</h2>
      </div>
      <Card type="product-card">
        <Input
          variant="text"
          placeholder="Select a document to upload (offline, local processing)"
          className="mb-[16px] w-full"
        />
        <div className="flex items-center gap-[8px]">
          <input
            type="file"
            className="block text-[15px] leading-[1.5] text-nvidia-ink"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
          <Button variant="primary" onClick={() => {}} disabled={!file}>
            Upload
          </Button>
        </div>
        {file && (
          <p className="mt-[12px] text-[15px] leading-[1.67] text-nvidia-mute">
            {file.name} — local processing only, no data leaves this machine
          </p>
        )}
      </Card>
      <Card type="product-card" className="mt-xl">
        <div role="group" aria-label="Document status" className="document-keys">
          {['All', 'Indexed', 'Pending'].map(status => (
            <button type="button" key={status} aria-pressed={filter === status}
              onClick={() => setFilter(status)}>
              {status} <b>{rows.filter(row => status === 'All' || row[3] === status).length}</b>
            </button>
          ))}
        </div>
        <Table
          columns={COLUMNS}
          rows={visibleRows.map((r) => [
            r[0],
            r[1],
            r[2],
            r[3],
            <button
              key={r[0]}
              type="button"
              onClick={() => handleDelete(r[0])}
              className="text-[15px] font-bold leading-[1.5] text-nvidia-green underline hover:text-nvidia-green-dark"
            >
              Delete
            </button>,
          ])}
          caption="Documents indexed locally — ChromaDB vector knowledge base"
        />
      </Card>

      <Modal
        isOpen={deleteModal.open}
        onClose={() => setDeleteModal({ open: false, name: '' })}
        onConfirm={confirmDelete}
        title={`Delete “${deleteModal.name}"?`}
        confirmLabel="Delete"
        cancelLabel="Cancel"
      >
        <p className="text-[15px] leading-[1.67] text-nvidia-body">
          This document will be removed from the local knowledge base. This action
          cannot be undone and no data leaves this machine.
        </p>
      </Modal>
    </div>
  );
}
