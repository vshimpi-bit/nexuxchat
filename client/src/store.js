import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import api from './api'

export const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user: null,
      isAuthenticated: false,

      login: async (email, password) => {
        const res = await api.post('/auth/login', { email, password })
        const { access_token, user_id, username, role } = res.data
        set({
          token: access_token,
          user: { id: user_id, username, role },
          isAuthenticated: true,
        })
        return res.data
      },

      register: async (username, email, password) => {
        const res = await api.post('/auth/register', { username, email, password })
        const { access_token, user_id, role } = res.data
        set({
          token: access_token,
          user: { id: user_id, username, role },
          isAuthenticated: true,
        })
        return res.data
      },

      logout: () => set({ token: null, user: null, isAuthenticated: false }),
    }),
    { name: 'nexuschat-auth' }
  )
)

export const useRoomStore = create((set, get) => ({
  rooms: [],
  currentRoom: null,
  members: [],

  fetchRooms: async () => {
    const res = await api.get('/rooms')
    set({ rooms: res.data })
  },

  setCurrentRoom: async (room) => {
    set({ currentRoom: room, members: [] })
    if (room) {
      try {
        const res = await api.get(`/rooms/${room.id}/members`)
        set({ members: res.data })
      } catch (e) {}
    }
  },

  addRoom: (room) => set((s) => ({ rooms: [...s.rooms, room] })),

  updateMemberStatus: (userId, status) =>
    set((s) => ({
      members: s.members.map((m) =>
        m.id === userId ? { ...m, status } : m
      ),
    })),

  addMember: (member) =>
    set((s) => ({
      members: s.members.some((m) => m.id === member.id)
        ? s.members
        : [...s.members, member],
    })),

  removeMember: (userId) =>
    set((s) => ({ members: s.members.filter((m) => m.id !== userId) })),
}))

export const useMessageStore = create((set, get) => ({
  messages: [],
  typingUsers: [],
  notifications: [],
  unreadCount: 0,

  setMessages: (messages) => set({ messages }),

  addMessage: (msg) =>
    set((s) => ({
      messages: [...s.messages, msg],
    })),

  addReaction: (messageId, emoji, userId, username) =>
    set((s) => ({
      messages: s.messages.map((m) => {
        if (m.id !== messageId) return m
        const existing = m.reactions.find((r) => r.emoji === emoji)
        if (existing) {
          if (existing.user_ids.includes(userId)) return m
          return {
            ...m,
            reactions: m.reactions.map((r) =>
              r.emoji === emoji
                ? { ...r, user_ids: [...r.user_ids, userId], count: r.count + 1 }
                : r
            ),
          }
        }
        return {
          ...m,
          reactions: [...m.reactions, { emoji, user_ids: [userId], count: 1 }],
        }
      }),
    })),

  setTypingUsers: (users) => set({ typingUsers: users }),

  fetchNotifications: async () => {
    const res = await api.get('/notifications')
    const unread = res.data.filter((n) => !n.is_read).length
    set({ notifications: res.data, unreadCount: unread })
  },

  clearMessages: () => set({ messages: [], typingUsers: [] }),
}))
