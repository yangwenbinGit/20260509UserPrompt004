<template>
  <div class="card" style="max-width: 400px; margin: 0 auto; margin-top: 60px;">
    <h1>注册</h1>
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    <form @submit.prevent="handleRegister">
      <div class="form-group">
        <label class="form-label">用户名</label>
        <input v-model="username" type="text" class="form-input" required placeholder="至少3个字符" />
      </div>
      <div class="form-group">
        <label class="form-label">密码</label>
        <input v-model="password" type="password" class="form-input" required placeholder="至少6个字符" />
      </div>
      <div class="form-group">
        <label class="form-label">确认密码</label>
        <input v-model="confirmPassword" type="password" class="form-input" required placeholder="再次输入密码" />
      </div>
      <button type="submit" class="btn btn-primary" style="width: 100%;" :disabled="loading">
        {{ loading ? '注册中...' : '注册' }}
      </button>
    </form>
    <p class="mt-4 text-center text-sm">
      已有账号？<router-link to="/login" style="color: #667eea;">立即登录</router-link>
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
const confirmPassword = ref('')
const error = ref('')
const loading = ref(false)

async function handleRegister() {
  error.value = ''
  if (password.value !== confirmPassword.value) {
    error.value = '两次输入的密码不一致'
    return
  }
  loading.value = true
  try {
    await authStore.register(username.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.response?.data?.detail || '注册失败'
  } finally {
    loading.value = false
  }
}
</script>
