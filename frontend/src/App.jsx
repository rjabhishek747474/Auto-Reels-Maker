import { useState, useEffect, useRef, useCallback } from 'react'
import './App.css'

// API Configuration
const API_BASE = '/api'

// Screens enum
const SCREEN = {
    HOME: 'home',
    PROCESSING: 'processing',
    REVIEW: 'review',
    RESULTS: 'results'
}

// Status helpers
const STATUS_INFO = {
    pending: { label: 'Pending', color: 'info' },
    downloading: { label: 'Downloading', color: 'info' },
    extracting_audio: { label: 'Extracting Audio', color: 'info' },
    transcribing: { label: 'Transcribing', color: 'info' },
    selecting_highlights: { label: 'AI Analysis', color: 'info' },
    awaiting_approval: { label: 'Review Required', color: 'warning' },
    cropping: { label: 'Cropping Video', color: 'info' },
    adding_subtitles: { label: 'Adding Subtitles', color: 'info' },
    finalizing: { label: 'Finalizing', color: 'info' },
    completed: { label: 'Completed', color: 'success' },
    failed: { label: 'Failed', color: 'error' },
    cancelled: { label: 'Cancelled', color: 'error' }
}

function App() {
    const [screen, setScreen] = useState(SCREEN.HOME)
    const [gpuStatus, setGpuStatus] = useState(null)
    const [sessionId, setSessionId] = useState(null)
    const [sessionData, setSessionData] = useState(null)
    const [inputValue, setInputValue] = useState('')
    const [autoApprove, setAutoApprove] = useState(false)
    const [error, setError] = useState(null)
    const [countdown, setCountdown] = useState(15)
    const fileInputRef = useRef(null)
    const wsRef = useRef(null)
    const countdownRef = useRef(null)

    // Fetch GPU status on mount
    useEffect(() => {
        fetch(`${API_BASE}/gpu-status`)
            .then(res => res.json())
            .then(setGpuStatus)
            .catch(err => console.error('Failed to fetch GPU status:', err))
    }, [])

    // WebSocket connection for real-time updates
    useEffect(() => {
        if (!sessionId) return

        const ws = new WebSocket(`ws://${window.location.host}/ws/${sessionId}`)
        wsRef.current = ws

        ws.onmessage = (event) => {
            const data = JSON.parse(event.data)

            if (data.type === 'status' || data.type === 'complete') {
                setSessionData(prev => ({ ...prev, ...data }))

                // Update screen based on status
                if (data.status === 'awaiting_approval') {
                    setScreen(SCREEN.REVIEW)
                    setCountdown(15)
                } else if (data.status === 'completed') {
                    setScreen(SCREEN.RESULTS)
                } else if (data.status === 'failed' || data.status === 'cancelled') {
                    setError(data.message || 'Processing failed')
                }
            }

            if (data.type === 'approval_needed') {
                setSessionData(prev => ({ ...prev, highlight: data.highlight }))
            }
        }

        ws.onerror = (err) => {
            console.error('WebSocket error:', err)
        }

        return () => {
            ws.close()
        }
    }, [sessionId])

    // Countdown timer for auto-approve
    useEffect(() => {
        if (screen !== SCREEN.REVIEW || autoApprove) return

        countdownRef.current = setInterval(() => {
            setCountdown(prev => {
                if (prev <= 1) {
                    handleApproval('approve')
                    return 0
                }
                return prev - 1
            })
        }, 1000)

        return () => {
            if (countdownRef.current) {
                clearInterval(countdownRef.current)
            }
        }
    }, [screen, autoApprove])

    // Process URL
    const handleProcessUrl = async () => {
        if (!inputValue.trim()) return
        setError(null)

        try {
            const res = await fetch(`${API_BASE}/process/url`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: inputValue, auto_approve: autoApprove })
            })

            if (!res.ok) {
                const err = await res.json()
                throw new Error(err.detail || 'Failed to start processing')
            }

            const data = await res.json()
            setSessionId(data.session_id)
            setScreen(SCREEN.PROCESSING)
        } catch (err) {
            setError(err.message)
        }
    }

    // Process file upload
    const handleFileUpload = async (file) => {
        if (!file) return
        setError(null)

        const formData = new FormData()
        formData.append('file', file)
        formData.append('auto_approve', autoApprove)

        try {
            const res = await fetch(`${API_BASE}/process/upload`, {
                method: 'POST',
                body: formData
            })

            if (!res.ok) {
                const err = await res.json()
                throw new Error(err.detail || 'Failed to upload file')
            }

            const data = await res.json()
            setSessionId(data.session_id)
            setScreen(SCREEN.PROCESSING)
        } catch (err) {
            setError(err.message)
        }
    }

    // Handle approval actions
    const handleApproval = async (action) => {
        if (countdownRef.current) {
            clearInterval(countdownRef.current)
        }

        try {
            await fetch(`${API_BASE}/sessions/${sessionId}/approve`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ action })
            })

            if (action === 'skip') {
                resetToHome()
            }
        } catch (err) {
            console.error('Approval failed:', err)
        }
    }

    // Download output
    const handleDownload = () => {
        window.open(`${API_BASE}/sessions/${sessionId}/download`, '_blank')
    }

    // Reset to home
    const resetToHome = () => {
        setScreen(SCREEN.HOME)
        setSessionId(null)
        setSessionData(null)
        setInputValue('')
        setError(null)
        setCountdown(15)
        if (wsRef.current) {
            wsRef.current.close()
        }
    }

    // Format time
    const formatTime = (seconds) => {
        const mins = Math.floor(seconds / 60)
        const secs = Math.floor(seconds % 60)
        return `${mins}:${secs.toString().padStart(2, '0')}`
    }

    return (
        <div className="app">
            {/* Header */}
            <header className="header">
                <div className="header-content">
                    <h1 className="logo" onClick={resetToHome}>
                        <span className="logo-icon">🎬</span>
                        <span>Reel Cutter</span>
                    </h1>

                    <div className="gpu-status">
                        {gpuStatus?.cuda_available ? (
                            <span className="badge badge-success">
                                ⚡ GPU: {gpuStatus.device_name?.split(' ')[1] || 'CUDA'}
                            </span>
                        ) : (
                            <span className="badge badge-warning">
                                🖥️ CPU Mode
                            </span>
                        )}
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="main">
                {/* Error Display */}
                {error && (
                    <div className="error-banner animate-fadeIn">
                        <span>⚠️ {error}</span>
                        <button onClick={() => setError(null)}>×</button>
                    </div>
                )}

                {/* HOME SCREEN */}
                {screen === SCREEN.HOME && (
                    <div className="screen home-screen animate-fadeIn">
                        <div className="hero">
                            <h2>AI-Powered Video Repurposing</h2>
                            <p>Transform long videos into engaging vertical reels automatically</p>
                        </div>

                        <div className="card upload-card">
                            {/* URL Input */}
                            <div className="input-group">
                                <label>YouTube URL</label>
                                <div className="input-row">
                                    <input
                                        type="text"
                                        placeholder="https://youtube.com/watch?v=..."
                                        value={inputValue}
                                        onChange={(e) => setInputValue(e.target.value)}
                                        onKeyPress={(e) => e.key === 'Enter' && handleProcessUrl()}
                                    />
                                    <button
                                        className="btn btn-primary"
                                        onClick={handleProcessUrl}
                                        disabled={!inputValue.trim()}
                                    >
                                        Process
                                    </button>
                                </div>
                            </div>

                            <div className="divider">
                                <span>or</span>
                            </div>

                            {/* File Upload */}
                            <div className="upload-zone" onClick={() => fileInputRef.current?.click()}>
                                <span className="upload-icon">📁</span>
                                <span>Drop video file or click to upload</span>
                                <span className="upload-hint">MP4, MKV, MOV, AVI, WebM</span>
                                <input
                                    ref={fileInputRef}
                                    type="file"
                                    accept="video/*"
                                    hidden
                                    onChange={(e) => handleFileUpload(e.target.files[0])}
                                />
                            </div>

                            {/* Options */}
                            <div className="options">
                                <label className="checkbox-label">
                                    <input
                                        type="checkbox"
                                        checked={autoApprove}
                                        onChange={(e) => setAutoApprove(e.target.checked)}
                                    />
                                    <span>Auto-approve highlights (15s timeout)</span>
                                </label>
                            </div>
                        </div>

                        <div className="features">
                            <div className="feature">
                                <span>🎤</span>
                                <span>GPU Transcription</span>
                            </div>
                            <div className="feature">
                                <span>🤖</span>
                                <span>AI Highlight Selection</span>
                            </div>
                            <div className="feature">
                                <span>📝</span>
                                <span>Auto Subtitles</span>
                            </div>
                            <div className="feature">
                                <span>📱</span>
                                <span>9:16 Vertical Format</span>
                            </div>
                        </div>
                    </div>
                )}

                {/* PROCESSING SCREEN */}
                {screen === SCREEN.PROCESSING && sessionData && (
                    <div className="screen processing-screen animate-fadeIn">
                        <div className="card processing-card">
                            <h2>{sessionData.video_title || 'Processing Video...'}</h2>

                            <div className="status-row">
                                <span className={`badge badge-${STATUS_INFO[sessionData.status]?.color || 'info'}`}>
                                    {STATUS_INFO[sessionData.status]?.label || sessionData.status}
                                </span>
                                <span className="session-id">Session: {sessionId}</span>
                            </div>

                            <div className="progress-section">
                                <div className="progress-bar">
                                    <div
                                        className="progress-bar-fill"
                                        style={{ width: `${sessionData.progress || 0}%` }}
                                    />
                                </div>
                                <span className="progress-text">{Math.round(sessionData.progress || 0)}%</span>
                            </div>

                            <div className="current-stage">
                                {sessionData.message || 'Initializing...'}
                            </div>

                            <button className="btn btn-secondary" onClick={resetToHome}>
                                Cancel
                            </button>
                        </div>
                    </div>
                )}

                {/* REVIEW SCREEN */}
                {screen === SCREEN.REVIEW && sessionData && (
                    <div className="screen review-screen animate-fadeIn">
                        <div className="card review-card">
                            <h2>Review Highlight</h2>

                            {sessionData.highlight && (
                                <div className="highlight-info">
                                    <div className="highlight-time">
                                        <span className="time-badge">
                                            {formatTime(sessionData.highlight.start)} → {formatTime(sessionData.highlight.end)}
                                        </span>
                                        <span className="duration">
                                            ({Math.round(sessionData.highlight.end - sessionData.highlight.start)}s clip)
                                        </span>
                                    </div>

                                    <div className="highlight-score">
                                        <span>Engagement Score:</span>
                                        <div className="score-bar">
                                            <div
                                                className="score-fill"
                                                style={{ width: `${(sessionData.highlight.score || 0.5) * 100}%` }}
                                            />
                                        </div>
                                        <span>{Math.round((sessionData.highlight.score || 0.5) * 100)}%</span>
                                    </div>

                                    {sessionData.highlight.reason && (
                                        <div className="highlight-reason">
                                            <strong>AI Reason:</strong> {sessionData.highlight.reason}
                                        </div>
                                    )}
                                </div>
                            )}

                            <div className="countdown-section">
                                <div className="countdown-ring">
                                    <svg viewBox="0 0 100 100">
                                        <circle
                                            cx="50" cy="50" r="45"
                                            fill="none"
                                            stroke="var(--color-bg-tertiary)"
                                            strokeWidth="6"
                                        />
                                        <circle
                                            cx="50" cy="50" r="45"
                                            fill="none"
                                            stroke="var(--color-accent)"
                                            strokeWidth="6"
                                            strokeDasharray={`${(countdown / 15) * 283} 283`}
                                            strokeLinecap="round"
                                            transform="rotate(-90 50 50)"
                                        />
                                    </svg>
                                    <span className="countdown-number">{countdown}</span>
                                </div>
                                <span className="countdown-label">Auto-approving in {countdown}s</span>
                            </div>

                            <div className="review-actions">
                                <button
                                    className="btn btn-primary btn-large"
                                    onClick={() => handleApproval('approve')}
                                >
                                    ✓ Approve
                                </button>
                                <button
                                    className="btn btn-secondary"
                                    onClick={() => handleApproval('regenerate')}
                                >
                                    🔄 Regenerate
                                </button>
                                <button
                                    className="btn btn-danger"
                                    onClick={() => handleApproval('skip')}
                                >
                                    ✕ Skip
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* RESULTS SCREEN */}
                {screen === SCREEN.RESULTS && sessionData && (
                    <div className="screen results-screen animate-fadeIn">
                        <div className="card results-card">
                            <div className="success-icon">✓</div>
                            <h2>Reel Ready!</h2>
                            <p className="video-title">{sessionData.video_title}</p>

                            {sessionData.output_path && (
                                <div className="output-info">
                                    <code>{sessionData.output_path.split(/[/\\]/).pop()}</code>
                                </div>
                            )}

                            <div className="results-actions">
                                <button
                                    className="btn btn-primary btn-large"
                                    onClick={handleDownload}
                                >
                                    ⬇️ Download Video
                                </button>
                                <button
                                    className="btn btn-secondary"
                                    onClick={resetToHome}
                                >
                                    Process Another Video
                                </button>
                            </div>
                        </div>
                    </div>
                )}
            </main>

            {/* Footer */}
            <footer className="footer">
                <span>Local AI Reel Cutter v1.0</span>
                <span>•</span>
                <span>All processing runs locally on your machine</span>
            </footer>
        </div>
    )
}

export default App
