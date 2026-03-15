import { useEffect } from 'react'
import { Toaster } from 'react-hot-toast'
import './index.css'

import { useAuthStore, useRoomStore } from './store'
import AuthPage from './components/AuthPage'
import ChatLayout from './components/ChatLayout'

export default function App() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)
  const fetchRooms = useRoomStore((s) => s.fetchRooms)

  useEffect(() => {
    if (isAuthenticated) {
      fetchRooms()
    }
  }, [isAuthenticated])

  return (
    <>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: 'var(--bg-700)',
            color: 'var(--text-100)',
            border: '1px solid var(--bg-500)',
            borderRadius: 10,
            fontSize: 13,
          },
        }}
      />
      {isAuthenticated ? <ChatLayout /> : <AuthPage />}
    </>
  )
}
