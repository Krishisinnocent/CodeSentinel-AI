import { useCallback, useEffect, useState } from 'react'
import { api } from '@/lib/api'

export default function AIReview({ analysisId }) {
  const [review, setReview] = useState(null)
  const [error, setError] = useState('')
  const active = ['queued', 'running'].includes(review?.status)

  const load = useCallback(async () => {
    try {
      setReview(await api.getReview(analysisId))
      setError('')
    } catch (e) {
      if (e.status !== 404) setError(e.message)
    }
  }, [analysisId])

  useEffect(() => { setReview(null); load() }, [load])
  useEffect(() => {
    if (!active) return
    const timer = setInterval(load, 3000)
    return () => clearInterval(timer)
  }, [active, load])

  const start = async () => {
    try {
      setError('')
      setReview(await api.startReview(analysisId))
    } catch (e) {
      setError(e.message)
    }
  }

  const report = review?.result?.report

  return (
    <section className="cs-card p-4 space-y-3">
      <h2 className="font-semibold">AI Review</h2>
      <button onClick={start} disabled={active}>
        {active ? 'Reviewing…' : 'Run AI review'}
      </button>
      {error && <p>{error}</p>}
      {review?.status === 'failed' && <p>Review failed: {review.error}</p>}
      {review?.status === 'completed' && review.error && <p>Some parts failed: {review.error}</p>}
      {report?.summary && <p>{report.summary}</p>}
      {['top_risks', 'recommendations'].map((key) => report?.[key]?.length > 0 && (
        <div key={key}>
          <h3>{key === 'top_risks' ? 'Top risks' : 'Recommendations'}</h3>
          <ul>{report[key].map((item, i) => <li key={i}>{item}</li>)}</ul>
        </div>
      ))}
    </section>
  )
}