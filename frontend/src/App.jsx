
import { useEffect, useState } from 'react'
import axios from 'axios'
import './App.css'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function App() {
  const [documents, setDocuments] = useState([])
  const [selectedDocument, setSelectedDocument] = useState('')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  const loadDocuments = async () => {
    try {
      const response = await axios.get(`${API}/documents`)
      setDocuments(response.data.documents || [])
    } catch {
      setError('Could not connect to the backend. Make sure FastAPI is running.')
    }
  }

  useEffect(() => {
    loadDocuments()
  }, [])

  const uploadDocument = async (event) => {
    const file = event.target.files[0]
    if (!file) return

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Please select a PDF file.')
      event.target.value = ''
      return
    }

    setUploading(true)
    setError('')

    try {
      const formData = new FormData()
      formData.append('file', file)

      await axios.post(`${API}/documents/upload`, formData)
      await loadDocuments()
    } catch (err) {
      setError(err.response?.data?.detail || 'PDF upload failed.')
    } finally {
      setUploading(false)
      event.target.value = ''
    }
  }

  const deleteDocument = async (documentId) => {
    if (!window.confirm('Delete this document?')) return

    try {
      await axios.delete(`${API}/documents/${documentId}`)
      setDocuments((current) =>
        current.filter((doc) => doc.document_id !== documentId),
      )
      if (selectedDocument === documentId) setSelectedDocument('')
    } catch {
      setError('Could not delete this document.')
    }
  }

  const sendQuestion = async (event) => {
    event.preventDefault()
    if (!question.trim() || loading) return

    const currentQuestion = question.trim()
    setMessages((current) => [
      ...current,
      { role: 'user', content: currentQuestion },
    ])
    setQuestion('')
    setLoading(true)
    setError('')

    try {
      const payload = {
        question: currentQuestion,
        top_k: 3,
        ...(selectedDocument ? { document_id: selectedDocument } : {}),
      }

      const response = await axios.post(`${API}/chat`, payload)

      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content: response.data.answer,
          sources: response.data.sources || [],
        },
      ])
    } catch (err) {
      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content:
            err.response?.data?.detail ||
            'Something went wrong. Please check your backend.',
          sources: [],
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><i className="bi bi-journal-richtext" /></div>
          <div>
            <h1>DocuMind</h1>
            <span>Knowledge assistant</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="section-label">YOUR WORKSPACE</p>
          <div className="workspace-item">
            <i className="bi bi-grid-1x2-fill" />
            <span>My documents</span>
            <span className="count">{documents.length}</span>
          </div>
        </div>

        <div className="documents-heading">
          <p className="section-label">LIBRARY</p>
          <label className="upload-button">
            <i className="bi bi-plus-lg" />
            {uploading ? 'Uploading...' : 'Add PDF'}
            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={uploadDocument}
              disabled={uploading}
              hidden
            />
          </label>
        </div>

        <div className="document-list">
          {documents.length === 0 ? (
            <p className="empty-documents">Your uploaded PDFs will appear here.</p>
          ) : (
            documents.map((doc) => {
              const id = doc.document_id
              return (
                <div
                  className={`document-item ${selectedDocument === id ? 'active' : ''}`}
                  key={id}
                >
                  <button
                    className="document-select"
                    onClick={() => setSelectedDocument(selectedDocument === id ? '' : id)}
                    title={doc.document_name}
                  >
                    <i className="bi bi-file-earmark-pdf" />
                    <span>{doc.document_name || 'Untitled PDF'}</span>
                  </button>
                  <button
                    className="delete-button"
                    onClick={() => deleteDocument(id)}
                    title="Delete document"
                  >
                    <i className="bi bi-trash3" />
                  </button>
                </div>
              )
            })
          )}
        </div>

        <div className="sidebar-footer">
          <div className="status-dot" />
          <span>Local workspace</span>
          <span className="version">v1.0</span>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <p className="breadcrumb">WORKSPACE <span>/</span> CHAT</p>
            <h2>Ask your documents</h2>
          </div>
          <div className="topbar-status">
            <span className="status-dot" /> AI assistant ready
          </div>
        </header>

        {error && (
          <div className="error-banner">
            <i className="bi bi-exclamation-circle" />
            {error}
            <button onClick={() => setError('')} aria-label="Dismiss">×</button>
          </div>
        )}

        <section className="chat-area">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon"><i className="bi bi-stars" /></div>
              <p className="eyebrow">YOUR DOCUMENTS, UNDERSTOOD</p>
              <h3>What would you like to know?</h3>
              <p className="welcome-description">
                Upload your PDFs and ask questions. DocuMind finds relevant
                passages and generates answers grounded in your documents.
              </p>
              <div className="suggestions">
                <button onClick={() => setQuestion('Summarize the main topics in my document.')}>
                  <i className="bi bi-card-text" />
                  Summarize my document
                </button>
                <button onClick={() => setQuestion('Explain the most important concepts.')}>
                  <i className="bi bi-lightbulb" />
                  Explain key concepts
                </button>
                <button onClick={() => setQuestion('What are the important points I should remember?')}>
                  <i className="bi bi-bookmark-star" />
                  Find important points
                </button>
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message, index) => (
                <div className={`message ${message.role}`} key={index}>
                  <div className="message-avatar">
                    {message.role === 'user' ? (
                      <i className="bi bi-person" />
                    ) : (
                      <i className="bi bi-stars" />
                    )}
                  </div>
                  <div className="message-content">
                    <p className="message-author">
                      {message.role === 'user' ? 'You' : 'DocuMind'}
                    </p>
                    <div className="message-text">{message.content}</div>
                    {message.sources?.length > 0 && (
                      <div className="sources">
                        <p className="sources-title">
                          <i className="bi bi-link-45deg" /> SOURCES
                        </p>
                        {message.sources.map((source, sourceIndex) => (
                          <div className="source-card" key={sourceIndex}>
                            <i className="bi bi-file-earmark-pdf" />
                            <div>
                              <strong>{source.document_name}</strong>
                              <span>Page {source.page_number}</span>
                              {source.excerpt && <p>{source.excerpt}</p>}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="message assistant">
                  <div className="message-avatar"><i className="bi bi-stars" /></div>
                  <div className="message-content">
                    <p className="message-author">DocuMind</p>
                    <p className="typing"><span /> <span /> <span /> Searching your documents...</p>
                  </div>
                </div>
              )}
            </div>
          )}
        </section>

        <footer className="chat-footer">
          <div className="selected-info">
            <i className="bi bi-filter" />
            {selectedDocument
              ? `Searching: ${documents.find((doc) => doc.document_id === selectedDocument)?.document_name || 'Selected document'}`
              : 'Searching across all documents'}
            {selectedDocument && (
              <button onClick={() => setSelectedDocument('')}>Clear filter</button>
            )}
          </div>
          <form className="chat-input-box" onSubmit={sendQuestion}>
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  sendQuestion(event)
                }
              }}
              placeholder="Ask anything about your documents..."
              rows="1"
            />
            <button type="submit" disabled={loading || !question.trim()}>
              <i className="bi bi-arrow-up" />
            </button>
          </form>
          <p className="disclaimer">
            DocuMind uses your uploaded documents to generate answers. Always verify important information.
          </p>
        </footer>
      </main>
    </div>
  )
}

export default App
