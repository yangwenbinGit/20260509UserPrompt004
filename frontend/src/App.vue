<template>
  <div>
    <nav class="navbar">
      <div class="navbar-inner">
        <router-link to="/" class="navbar-brand">📊 在线投票系统</router-link>
        <div class="nav-links">
          <router-link to="/" class="nav-link">投票列表</router-link>
          <template v-if="authStore.isAuthenticated">
            <router-link to="/create" class="nav-link">创建投票</router-link>
            <div class="user-info">
              <span class="username">{{ authStore.username }}</span>
              <button @click="logout" class="btn btn-secondary">退出</button>
            </div>
          </template>
          <template v-else>
            <router-link to="/login" class="nav-link">登录</router-link>
            <router-link to="/register" class="btn btn-primary">注册</router-link>
          </template>
        </div>
      </div>
    </nav>
    <div class="container">
      <router-view />
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const router = useRouter()
const authStore = useAuthStore()

function logout() {
  authStore.logout()
  router.push('/')
}
</script>
