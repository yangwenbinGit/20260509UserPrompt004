<template>
  <div class="card" style="max-width: 600px; margin: 0 auto;">
    <h1>创建投票</h1>
    <div v-if="error" class="alert alert-error">{{ error }}</div>
    
    <form @submit.prevent="handleSubmit">
      <div class="form-group">
        <label class="form-label">投票标题 *</label>
        <input v-model="form.title" type="text" class="form-input" required placeholder="请输入投票标题" />
      </div>

      <div class="form-group">
        <label class="form-label">描述（可选）</label>
        <textarea v-model="form.description" class="form-input form-textarea" placeholder="请输入投票描述"></textarea>
      </div>

      <div class="form-group">
        <label class="form-label">截止时间 *</label>
        <input v-model="form.deadline" type="datetime-local" class="form-input" required />
      </div>

      <div class="form-group">
        <label class="flex items-center gap-2 cursor-pointer" style="user-select: none;">
          <input v-model="form.is_anonymous" type="checkbox" />
          <span>匿名投票（不显示投票者信息）</span>
        </label>
      </div>

      <div class="form-group">
        <label class="form-label">投票选项 *（至少2个）</label>
        <div v-for="(option, index) in form.options" :key="index" class="option-input-row">
          <input v-model="option.text" type="text" class="form-input" placeholder="选项内容" required />
          <button v-if="form.options.length > 2" type="button" class="btn btn-danger" @click="removeOption(index)">删除</button>
        </div>
        <button type="button" class="btn btn-secondary mt-2" @click="addOption" :disabled="form.options.length >= 10">
          + 添加选项
        </button>
      </div>

      <div class="flex gap-2 mt-4">
        <button type="submit" class="btn btn-primary" :disabled="loading">
          {{ loading ? '创建中...' : '创建投票' }}
        </button>
        <button type="button" class="btn btn-secondary" @click="$router.back()">取消</button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const form = ref({
  title: '',
  description: '',
  deadline: '',
  is_anonymous: false,
  options: [
    { text: '' },
    { text: '' }
  ]
})

const error = ref('')
const loading = ref(false)

function addOption() {
  if (form.value.options.length < 10) {
    form.value.options.push({ text: '' })
  }
}

function removeOption(index) {
  if (form.value.options.length > 2) {
    form.value.options.splice(index, 1)
  }
}

async function handleSubmit() {
  error.value = ''
  
  const validOptions = form.value.options.filter(o => o.text.trim())
  if (validOptions.length < 2) {
    error.value = '请至少输入2个有效选项'
    return
  }

  if (!form.value.deadline) {
    error.value = '请选择截止时间'
    return
  }

  const deadline = new Date(form.value.deadline)
  if (deadline <= new Date()) {
    error.value = '截止时间必须在当前时间之后'
    return
  }

  loading.value = true
  try {
    const response = await axios.post('/api/polls', {
      title: form.value.title,
      description: form.value.description || null,
      deadline: deadline.toISOString(),
      is_anonymous: form.value.is_anonymous,
      options: validOptions
    }, {
      headers: { Authorization: `Bearer ${authStore.token}` }
    })
    router.push(`/poll/${response.data.id}`)
  } catch (e) {
    console.error('Create poll error:', e)
    console.error('Response:', e.response)
    error.value = e.response?.data?.detail || e.message || '创建失败，请检查控制台'
  } finally {
    loading.value = false
  }
}
</script>
