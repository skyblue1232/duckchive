import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, authEvents, getToken, setToken } from '../api/client'
import { connect } from '../lib/realtime'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const token = ref(getToken())
  const ready = ref(false)
  const loggedIn = computed(() => !!user.value)

  function apply(res) {
    token.value = res.token
    setToken(res.token)
    user.value = res.user
    connect(res.token)
  }

  async function init() {
    if (token.value) {
      try {
        user.value = (await api.me()).user
      } catch (e) {
        if (e.status === 401) clear()
      }
    }
    connect(token.value)
    ready.value = true
  }

  async function login(username, password) {
    apply(await api.login({ username, password }))
  }
  async function signup(username, password, nickname) {
    apply(await api.signup({ username, password, nickname }))
  }
  function clear() {
    token.value = ''
    setToken('')
    user.value = null
  }
  function logout() {
    clear()
    connect('')
  }
  async function updateProfile(patch) {
    user.value = (await api.patchMe(patch)).user
  }

  authEvents.addEventListener('expired', () => {
    if (user.value) logout()
  })

  return { user, token, ready, loggedIn, init, login, signup, logout, updateProfile }
})
