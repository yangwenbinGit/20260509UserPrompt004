<template>
  <div class="card" style="max-width: 400px; margin: 0 auto; margin-top: 60px;">
    <h1>登录</h1>
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <form @submit.prevent="handleLogin">
      <div class="form-group">
        <label class="form-label">用户名</label>
        <input v-model="username" type="text" class="form-input" required placeholder="请输入用户名" />
      </div>
      <div class="form-group">
        <label class="form-label">密码</label>
        <input v-model="password" type="password" class="form-input" required placeholder="请输入密码" />
      </div>
      <button type="submit" class="btn btn-primary" style="width: 100%;" :disabled="loading">
        {{ loading ? '登录中...' : '登录' }}
      </button>
    </form>
    <p class="mt-4 text-center text-sm">
      还没有账号？<router-link to="/register" style="color: #667eea;">立即注册</router-link>
    </p>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function handleLogin() {
  error.value = ''
  loading.value = true
  try {
    await authStore.login(username.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.response?.data?.detail || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>
