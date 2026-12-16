<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { request } from '@/api/client.ts'
import { Globe, Loader2 } from 'lucide-vue-next'

const loading = ref(true)
const saving = ref(false)
const allowWebSearch = ref(true)
const error = ref('')
const notice = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const d = await request<{ allow_web_search: boolean }>('/search-config')
    allowWebSearch.value = d.allow_web_search !== false
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : '加载联网搜索配置失败'
  } finally {
    loading.value = false
  }
}

async function toggle() {
  if (saving.value) return
  saving.value = true
  error.value = ''
  notice.value = ''
  const nextVal = !allowWebSearch.value
  try {
    const d = await request<{ ok: boolean; allow_web_search: boolean }>('/search-config', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ allow_web_search: nextVal }),
    })
    allowWebSearch.value = d.allow_web_search !== false
    notice.value = allowWebSearch.value ? '已允许下游继续使用联网搜索' : '已禁止下游触发联网搜索'
  } catch (e: unknown) {
    error.value = e instanceof Error ? e.message : '保存失败'
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  void load()
})
</script>

<template>
  <div class="bg-white border border-gray-200/80 rounded-2xl p-5 shadow-xs space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-start gap-3">
        <div class="w-9 h-9 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center shrink-0">
          <Globe class="w-4 h-4" />
        </div>
        <div>
          <h3 class="text-sm font-semibold text-gray-900">下游联网搜索（Google Search）</h3>
          <p class="text-xs text-gray-500 mt-0.5">
            默认开启。关闭后将自动屏蔽下游客户端传入的联网搜索工具，不再触发 Google 搜索。
          </p>
        </div>
      </div>

      <button
        type="button"
        :disabled="loading || saving"
        :class="[
          'relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out disabled:opacity-50',
          allowWebSearch ? 'bg-brand-600' : 'bg-gray-200',
        ]"
        @click="toggle"
      >
        <span
          :class="[
            'pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-sm ring-0 transition duration-200 ease-in-out',
            allowWebSearch ? 'translate-x-5' : 'translate-x-0',
          ]"
        />
      </button>
    </div>

    <div class="flex items-center gap-2 text-xs">
      <Loader2 v-if="loading || saving" class="w-3.5 h-3.5 animate-spin text-gray-400" />
      <span v-if="error" class="text-red-600">{{ error }}</span>
      <span v-else-if="notice" class="text-emerald-600">{{ notice }}</span>
      <span v-else class="text-gray-500">
        当前状态：{{ allowWebSearch ? '允许下游联网搜索（已开启）' : '已屏蔽下游联网搜索（已关闭）' }}
      </span>
    </div>
  </div>
</template>
