import { useEffect, useRef } from 'react'
import Quill from 'quill'
import 'quill/dist/quill.snow.css'

export default function QuillEditor({ onSubmit }) {
  const containerRef = useRef(null)
  const quillRef = useRef(null)

  useEffect(() => {
    if (quillRef.current) return

    const quill = new Quill(containerRef.current, {
      theme: 'snow',
      modules: {
        toolbar: {
          container: [
            ['bold', 'italic', 'underline', 'strike'],
            [{ header: [1, 2, 3, false] }],
            [{ list: 'ordered' }, { list: 'bullet' }],
            ['link', 'image'],
            ['clean']
          ],
          handlers: {
            image: () => handleImageUpload(quill)
          }
        }
      }
    })

    quillRef.current = quill
  }, [])

  const handleImageUpload = async (quill) => {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = 'image/*'
    input.click()

    input.onchange = async () => {
      const file = input.files[0]
      const formData = new FormData()
      formData.append('image', file)

      const res = await fetch('/upload', { method: 'POST', body: formData })
      const { url } = await res.json()

      const range = quill.getSelection()
      quill.insertEmbed(range.index, 'image', e.target.result)
    }
  }

  const handleSubmit = async () => {
    const html = quillRef.current.root.innerHTML

    await fetch('/submit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: html })
    })

    onSubmit?.()
  }

  return (
    <div>
      <div ref={containerRef} style={{ height: '400px' }} />
      <button onClick={handleSubmit} style={{ marginTop: '10px' }}>
        Submit
      </button>
    </div>
  )
}