import { useRef, useEffect, useCallback } from 'react'
import { useAuthStore, useMessageStore, useRoomStore } from '../store'
import toast from 'react-hot-toast'

const WS_BASE = `ws://localhost:8000`

export function useWebSocket(roomId) {
  const wsRef = useRef(null)
  const token = useAuthStore((s) => s.token)
  const { addMessage, addReaction, setTypingUsers } = useMessageStore()
  const { addMember, removeMember, updateMemberStatus } = useRoomStore()

  const connect = useCallback(() => {
    if (!roomId || !token) return
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket(`${WS_BASE}/ws/${roomId}?token=${token}`)
    wsRef.current = ws

    ws.onopen = () => {
      console.log(`[WS] Connected to room ${roomId}`)
    }

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)

      switch (data.type) {
        case 'receive_message':
          addMessage(data)
          break

        case 'user_joined':
          addMember({
            id: data.user_id,
            username: data.username,
            avatar_url: data.avatar_url,
            status: 'online',
            role: 'member',
          })
          toast(`${data.username} joined the room`, { icon: '👋' })
          break

        case 'user_left':
          removeMember(data.user_id)
          toast(`${data.username} left the room`, { icon: '🚪' })
          break

        case 'typing':
          setTypingUsers(data.typing_users || [])
          // Clear after 3s
          setTimeout(() => setTypingUsers([]), 3000)
          break

        case 'reaction':
          addReaction(data.message_id, data.emoji, data.user_id, data.username)
          break

        case 'command_result':
          if (data.success) {
            toast.success(data.message)
          } else {
            toast.error(data.message)
          }
          break

        case 'system_message':
          addMessage({
            id: Date.now(),
            type: 'system',
            message_text: data.message,
            timestamp: data.timestamp,
            reactions: [],
          })
          break

        case 'error':
          toast.error(data.message)
          break

        default:
          break
      }
    }

    ws.onerror = () => {
      console.error('[WS] Connection error')
    }

    ws.onclose = (e) => {
      console.log(`[WS] Disconnected (code: ${e.code})`)
      wsRef.current = null
      // Auto-reconnect after 3s on unexpected close
      if (e.code !== 1000 && e.code !== 4001 && e.code !== 4003) {
        setTimeout(connect, 3000)
      }
    }
  }, [roomId, token])

  useEffect(() => {
    connect()
    return () => {
      if (wsRef.current) {
        wsRef.current.close(1000, 'Component unmounted')
        wsRef.current = null
      }
    }
  }, [connect])

  const sendMessage = useCallback((messageText, parentId = null, fileData = null) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: 'send_message',
        message_text: messageText,
        parent_id: parentId,
        ...(fileData || {}),
      }))
    }
  }, [])

  const sendTyping = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'typing' }))
    }
  }, [])

  const sendReaction = useCallback((messageId, emoji) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: 'reaction',
        message_id: messageId,
        emoji,
      }))
    }
  }, [])

  return { sendMessage, sendTyping, sendReaction }
}
