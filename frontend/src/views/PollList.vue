<template>
  <div>
    <div class="flex justify-between items-center mb-4">
      <h1>投票列表</h1>
      <router-link v-if="authStore.isAuthenticated" to="/create" class="btn btn-primary">+ 创建投票</router-link>
    </div>

    <div v-if="loading" class="text-center py-8 text-muted">加载中...</div>

    <div v-else-if="polls.length === 0" class="empty-state">
      <div class="empty-state-icon">📭</div>
      <h3>暂无投票</h3>
      <p class="mt-2">
        <router-link v-if="authStore.isAuthenticated" to="/create" style="color: #667eea;">点击创建第一个投票</router-link>
        <span v-else>请先登录后创建投票</span>
      </p>
    </div>

    <div v-else>
      <div v-for="poll in polls" :key="poll.id" class="poll-card" @click="goToPoll(poll.id)">
        <div class="poll-card-header">
          <h3 class="poll-card-title">{{ poll.title }}</h3>
          <div class="flex gap-2">
            <span v-if="poll.is_anonymous" class="badge badge-anonymous">🔒 匿名</span>
            <span class="badge" :class="poll.is_active ? 'badge-active' : 'badge-expired'">
              {{ poll.is_active ? '🟢 进行中' : '🔴 已结束' }}
            </span>
          </div>
        </div>
        <div class="poll-card-meta">
          <span class="text-sm text-muted">创建者: {{ poll.creator?.username || '未知' }}</span>
          <span class="text-sm text-muted">截止: {{ formatDate(poll.deadline) }}</span>
        </div>
        <div class="poll-card-footer">
          <span class="poll-card-stats">📊 已投票: {{ poll.total_votes }} 票</span>
          <span class="text-sm text-muted">点击查看详情 →</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()
const polls = ref([])
const loading = ref(true)

function formatDate(dateStr) {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit'
  })
}

async function fetchPolls() {
  try {
    const headers = {}
    if (authStore.token) {
      headers['Authorization'] = `Bearer ${authStore.token}`
    }
    const response = await axios.get('/api/polls', { headers })
    polls.value = response.data
  } catch (e) {
    console.error('Failed to fetch polls:', e)
  } finally {
    loading.value = false
  }
}

function goToPoll(id) {
  router.push(`/poll/${id}`)
}

onMounted(() => {
  fetchPolls()
})
</script>
