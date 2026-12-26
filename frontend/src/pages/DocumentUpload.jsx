// README-described document upload page: file input + document table.
import React from 'react'
import Input from '../components/Input'
import Button from '../components/Button'
import Table from '../components/Table'
import Card from '../components/Card'

const COLUMNS = ['Document', 'Type', 'Size', 'Status', 'Action']
const ROWS = [
  ['research.pdf', 'PDF', '2.4 MB', 'Indexed', 'Delete'],
  ['manual.docx', 'DOCX', '1.1 MB', 'Indexed', 'Delete'],
  ['notes.txt', 'TXT', '12 KB', 'Pending', 'Delete'],
]

export default function DocumentUpload() {
  const [file, setFile] = React.useState(null)

  return (
    <div className="max-w-[1280px] mx-auto px-[24px] py-section">
      <div className="flex items-center gap-[12px] mb-section">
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
        <Table columns={COLUMNS} rows={ROWS} />
      </Card>
    </div>
  )
}
