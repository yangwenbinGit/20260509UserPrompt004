<template>
  <div>
    <button @click="$router.back()" class="btn btn-secondary mb-4">← 返回列表</button>

    <div v-if="loading" class="card text-center py-8 text-muted">加载中...</div>

    <template v-else-if="poll">
      <div class="card">
        <div class="flex justify-between items-start mb-4">
          <div>
            <h1>{{ poll.title }}</h1>
            <p v-if="poll.description" class="text-muted mt-2">{{ poll.description }}</p>
          </div>
          <div class="flex gap-2 flex-wrap" style="justify-content: flex-end;">
            <span v-if="poll.is_anonymous" class="badge badge-anonymous">🔒 匿名投票</span>
            <span class="badge" :class="poll.is_active ? 'badge-active' : 'badge-expired'">
              {{ poll.is_active ? '🟢 进行中' : '🔴 已结束' }}
            </span>
          </div>
        </div>

        <div class="flex gap-4 flex-wrap mb-4 text-sm text-muted">
          <span>👤 创建者: {{ poll.creator?.username || '未知' }}</span>
          <span>📅 截止: {{ formatDate(poll.deadline) }}</span>
          <span>📊 总票数: {{ poll.total_votes }}</span>
        </div>

        <div class="flex items-center gap-2 mb-4">
          <span class="real-time-badge">
            <span class="pulse">●</span>
            实时更新中
          </span>
        </div>

        <div v-if="error" class="alert alert-error">{{ error }}</div>
        <div v-if="success" class="alert alert-success">{{ success }}</div>

        <template v-if="!poll.has_voted && poll.is_active">
          <div v-if="!authStore.isAuthenticated" class="alert alert-error">
            请先 <router-link to="/login" style="color: #991b1b; font-weight: 500;">登录</router-link> 后参与投票
          </div>
          <div v-else>
            <h3 class="mb-4">请选择您的投票：</h3>
            <div v-for="option in poll.options" :key="option.id" 
                 class="option-item" 
                 :class="{ selected: selectedOption === option.id }"
                 @click="selectedOption = option.id">
              <div class="option-radio" :class="{ checked: selectedOption === option.id }">
                <div v-if="selectedOption === option.id" class="option-radio-inner"></div>
              </div>
              <span class="option-text">{{ option.text }}</span>
            </div>
            <button @click="submitVote" class="btn btn-primary mt-4" :disabled="!selectedOption || voting">
              {{ voting ? '提交中...' : '提交投票' }}
            </button>
          </div>
        </template>

        <template v-else>
          <div v-if="poll.has_voted && poll.is_active" class="alert alert-success mb-4">
            ✅ 您已完成投票，以下是实时结果
          </div>

          <h3 class="mb-4">投票结果：</h3>
          <div v-for="option in poll.options" :key="option.id" class="option-results">
            <div class="option-results-header">
              <span class="option-results-text">{{ option.text }}</span>
              <span>
                <span class="option-results-count">{{ option.votes_count }} 票</span>
                <span class="option-results-percent">({{ option.percentage || 0 }}%)</span>
              </span>
            </div>
            <div class="progress-bar">
              <div class="progress-fill" :style="{ width: (option.percentage || 0) + '%' }"></div>
            </div>

            <div v-if="showDetails && !poll.is_anonymous" class="voter-list">
              <div v-if="option.voters && option.voters.length > 0">
                <div v-for="voter in option.voters" :key="voter.user_id" class="voter-item">
                  <span class="voter-username">{{ voter.username }}</span>
                  <span>{{ formatDate(voter.voted_at) }}</span>
                </div>
              </div>
              <div v-else class="text-muted" style="font-size: 13px; padding: 8px 0;">
                {{ option.votes_count > 0 ? '暂无投票人信息' : '该选项暂无投票' }}
              </div>
            </div>
          </div>

          <div v-if="poll.is_creator" class="mt-4 pt-4" style="border-top: 1px solid #e5e7eb;">
            <h3 class="mb-4">🔧 管理操作</h3>
            <div class="flex gap-2 flex-wrap">
              <button @click="toggleDetails" class="btn btn-secondary">
                {{ showDetails ? '隐藏详细' : '查看详细投票' }}
              </button>
              <button @click="exportData" class="btn btn-success">📥 导出数据</button>
            </div>
          </div>
        </template>
      </div>
    </template>

    <div v-else class="card text-center py-8">
      <h3>投票不存在</h3>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const authStore = useAuthStore()

const poll = ref(null)
const loading = ref(true)
const error = ref('')
const success = ref('')
const selectedOption = ref(null)
const voting = ref(false)
const showDetails = ref(false)
let ws = null

function formatDate(dateStr) {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit'
  })
}

async function fetchPoll() {
  try {
    const headers = {}
    if (authStore.token) {
      headers['Authorization'] = `Bearer ${authStore.token}`
    }
    const response = await axios.get(`/api/polls/${route.params.id}`, { headers })
    poll.value = response.data
    error.value = ''
  } catch (e) {
    error.value = '加载失败'
  } finally {
    loading.value = false
  }
}

function connectWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/ws/polls/${route.params.id}`
  
  try {
    ws = new WebSocket(wsUrl)
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      if (data.type === 'vote_update' && poll.value) {
        poll.value.total_votes = data.total_votes
        data.options.forEach(opt => {
          const option = poll.value.options.find(o => o.id === opt.id)
          if (option) {
            option.votes_count = opt.votes_count
            option.percentage = data.total_votes > 0 
              ? Math.round((opt.votes_count / data.total_votes * 100) * 10) / 10 
              : 0
          }
        })
      }
    }
    
    ws.onerror = () => {
      console.log('WebSocket error')
    }
    
    ws.onclose = () => {
      console.log('WebSocket closed, reconnecting...')
      setTimeout(connectWebSocket, 3000)
    }
  } catch (e) {
    console.log('WebSocket connection failed')
  }
}

async function submitVote() {
  if (!selectedOption.value || !authStore.isAuthenticated) return
  
  error.value = ''
  success.value = ''
  voting.value = true
  
  try {
    const response = await axios.post(
      `/api/polls/${route.params.id}/vote`,
      { option_id: selectedOption.value },
      { headers: { Authorization: `Bearer ${authStore.token}` } }
    )
    poll.value = response.data
    success.value = '投票成功！'
    selectedOption.value = null
  } catch (e) {
    error.value = e.response?.data?.detail || '投票失败'
  } finally {
    voting.value = false
  }
}

async function toggleDetails() {
  if (!showDetails.value) {
    const hasVoters = poll.value.options.every(opt => opt.voters && opt.voters.length >= 0)
    
    if (!hasVoters) {
      try {
        const response = await axios.get(`/api/polls/${route.params.id}/details`, {
          headers: { Authorization: `Bearer ${authStore.token}` }
        })
        const detailedOptions = response.data.options
        poll.value.options.forEach(opt => {
          const detailed = detailedOptions.find(d => d.id === opt.id)
          if (detailed) {
            opt.voters = detailed.voters || []
          } else {
            opt.voters = []
          }
        })
      } catch (e) {
        console.error('Failed to load details:', e)
        error.value = e.response?.data?.detail || '加载详细信息失败'
        return
      }
    }
  }
  showDetails.value = !showDetails.value
}

async function exportData() {
  try {
    const response = await axios.get(`/api/polls/${route.params.id}/export`, {
      headers: { Authorization: `Bearer ${authStore.token}` },
      responseType: 'blob'
    })
    
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `poll_${route.params.id}.csv`)
    document.body.appendChild(link)
    link.click()
    link.remove()
  } catch (e) {
    error.value = '导出失败'
  }
}

onMounted(() => {
  fetchPoll()
  connectWebSocket()
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
})
</script>
