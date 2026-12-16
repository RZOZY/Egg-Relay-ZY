<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { request } from '@/api/client.ts'
import { Check, Loader2, RefreshCw, Save, ChevronDown, ChevronRight } from 'lucide-vue-next'
import { useCollapse } from '@/composables/useCollapse.ts'

interface FilterConfig {
  mode: 'versions' | 'explicit' | 'all'
  versions: string[]
  models: string[]
}
interface Group {
  version: string
  models: string[]
}

const loading = ref(true)
const saving = ref(false)
const error = ref('')
const notice = ref('')

const mode = ref<FilterConfig['mode']>('versions')
const selectedVersions = ref<string[]>([])
const selectedModels = ref<string[]>([])
const groups = ref<Group[]>([])
const totalModels = ref(0)

const allowedCount = computed(() => {
  if (mode.value === 'all') return totalModels.value
  if (mode.value === 'explicit') return selectedModels.value.length
  const set = new Set(selectedVersions.value)
  return groups.value
    .filter((g) => set.has(g.version))
    .reduce((n, g) => n + g.models.length, 0)
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await request<{
      config: FilterConfig
      groups: Group[]
      total_models: number
    }>('/model-filter')
    mode.value = data.config.mode
    selectedVersions.value = [...(data.config.versions || [])]
    selectedModels.value = [...(data.config.models || [])]
    groups.value = data.groups || []
    totalModels.value = data.total_models || 0
  } catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  error.value = ''
  notice.value = ''
  try {
    await request('/model-filter', {
      method: 'PUT',
      body: JSON.stringify({
        mode: mode.value,
        versions: selectedVersions.value,
        models: selectedModels.value,
      }),
    })
    notice.value = '已保存，刷新客户端模型列表即可看到变化'
    setTimeout(() => (notice.value = ''), 4000)
  } catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  } finally {
    saving.value = false
  }
}

function toggleVersion(v: string) {
  const i = selectedVersions.value.indexOf(v)
  if (i >= 0) selectedVersions.value.splice(i, 1)
  else selectedVersions.value.push(v)
}

function toggleModel(m: string) {
  const i = selectedModels.value.indexOf(m)
  if (i >= 0) selectedModels.value.splice(i, 1)
  else selectedModels.value.push(m)
}

function selectOnly(target: string[]) {
  selectedVersions.value = [...target]
  mode.value = 'versions'
}

function allowAll() {
  mode.value = 'all'
}

const { collapsed, toggle } = useCollapse('model-filter')

onMounted(load)
</script>

<template>
  <div class="bg-white border border-gray-200/80 rounded-2xl shadow-xs overflow-hidden">
    <div
      class="px-5 py-4 border-b border-gray-100 flex items-start justify-between gap-3 cursor-pointer select-none hover:bg-gray-50/70 transition-colors"
      :class="collapsed ? 'border-b-0' : ''"
      @click="toggle"
    >
      <div class="flex items-start gap-2">
        <component :is="collapsed ? ChevronRight : ChevronDown" class="w-4 h-4 mt-0.5 text-gray-400 shrink-0" />
        <div>
        <h3 class="text-sm font-bold text-gray-900">OpenAI 模型白名单</h3>
        <p class="text-xs text-gray-400 mt-0.5">
          只有勾选的模型会出现在 <code class="text-gray-600">/v1/models</code> 里，
          客户端下拉框就只会显示这些。当前允许
          <span class="text-brand-600 font-semibold">{{ allowedCount }}</span> / {{ totalModels }} 个。
        </p>
      </div>
      </div>
      <button
        type="button"
        class="text-xs px-2.5 py-1.5 rounded-lg border border-gray-200 text-gray-600 hover:bg-gray-50 cursor-pointer flex items-center gap-1 shrink-0"
        :disabled="loading"
        @click.stop="load"
      >
        <RefreshCw class="w-3.5 h-3.5" :class="loading ? 'animate-spin' : ''" /> 重新读取
      </button>
    </div>

    <div v-show="!collapsed">
    <div v-if="loading" class="px-5 py-8 text-center text-sm text-gray-400">
      <Loader2 class="w-4 h-4 animate-spin inline mr-2" />加载中…
    </div>

    <div v-else class="p-5 space-y-4">
      <!-- 模式 -->
      <div class="flex items-center gap-2 flex-wrap">
        <span class="text-xs text-gray-500 mr-1">模式：</span>
        <button
          v-for="opt in ([
            ['versions', '按版本'],
            ['explicit', '指定模型'],
            ['all', '全部放开'],
          ] as const)"
          :key="opt[0]"
          type="button"
          class="text-xs px-3 py-1.5 rounded-lg border cursor-pointer transition-colors"
          :class="
            mode === opt[0]
              ? 'bg-brand-500 text-white border-brand-500'
              : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
          "
          @click="mode = opt[0]"
        >
          {{ opt[1] }}
        </button>
      </div>

      <!-- 快捷 -->
      <div v-if="mode === 'versions'" class="flex items-center gap-2 flex-wrap text-xs">
        <span class="text-gray-400">快捷：</span>
        <button
          type="button"
          class="px-2 py-1 rounded border border-gray-200 hover:bg-gray-50 cursor-pointer"
          @click="selectOnly(['3.6', '3.8', '4'])"
        >3.6 + 3.8 + 4</button>
        <button
          type="button"
          class="px-2 py-1 rounded border border-gray-200 hover:bg-gray-50 cursor-pointer"
          @click="selectOnly(['3.8', '4'])"
        >只要 3.8 + 4</button>
        <button
          type="button"
          class="px-2 py-1 rounded border border-gray-200 hover:bg-gray-50 cursor-pointer"
          @click="allowAll()"
        >全部放开</button>
      </div>

      <!-- 按版本勾选 -->
      <div v-if="mode === 'versions'" class="grid grid-cols-1 sm:grid-cols-2 gap-2">
        <button
          v-for="g in groups"
          :key="g.version"
          type="button"
          class="text-left px-3 py-2 rounded-lg border cursor-pointer transition-colors"
          :class="
            selectedVersions.includes(g.version)
              ? 'border-brand-300 bg-brand-50/60'
              : 'border-gray-200 bg-white hover:bg-gray-50'
          "
          @click="toggleVersion(g.version)"
        >
          <div class="flex items-center gap-2">
            <span
              class="w-4 h-4 rounded border flex items-center justify-center shrink-0"
              :class="
                selectedVersions.includes(g.version)
                  ? 'bg-brand-500 border-brand-500'
                  : 'border-gray-300'
              "
            >
              <Check v-if="selectedVersions.includes(g.version)" class="w-3 h-3 text-white" />
            </span>
            <span class="text-sm font-semibold text-gray-900">{{ g.version }}</span>
            <span class="text-[11px] text-gray-400">{{ g.models.length }} 个</span>
          </div>
          <div class="text-[11px] text-gray-400 mt-1 truncate pl-6">
            {{ g.models.slice(0, 3).join('、') }}{{ g.models.length > 3 ? ' …' : '' }}
          </div>
        </button>
      </div>

      <!-- 指定模型 -->
      <div v-else-if="mode === 'explicit'" class="space-y-3 max-h-80 overflow-y-auto pr-1">
        <div v-for="g in groups" :key="g.version">
          <div class="text-[11px] font-semibold text-gray-400 mb-1">{{ g.version }}</div>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="m in g.models"
              :key="m"
              type="button"
              class="text-[11px] px-2 py-1 rounded border font-mono cursor-pointer transition-colors"
              :class="
                selectedModels.includes(m)
                  ? 'bg-brand-500 text-white border-brand-500'
                  : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
              "
              @click="toggleModel(m)"
            >{{ m }}</button>
          </div>
        </div>
      </div>

      <div v-else class="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
        全部放开：所有 {{ totalModels }} 个模型都会出现在 <code>/v1/models</code> 里。
      </div>

      <!-- 提示 -->
      <div v-if="error" class="text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-lg px-3 py-2">
        {{ error }}
      </div>
      <div v-if="notice" class="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">
        {{ notice }}
      </div>

      <!-- 保存 -->
      <div class="flex items-center gap-3 pt-1">
        <button
          type="button"
          class="text-xs px-4 py-2 rounded-lg bg-brand-500 text-white font-medium hover:bg-brand-600 cursor-pointer flex items-center gap-1.5 disabled:opacity-50"
          :disabled="saving"
          @click="save"
        >
          <Loader2 v-if="saving" class="w-3.5 h-3.5 animate-spin" />
          <Save v-else class="w-3.5 h-3.5" />
          {{ saving ? '保存中…' : '保存' }}
        </button>
        <span class="text-[11px] text-gray-400">
          保存后立即生效，不需要重启服务
        </span>
      </div>
    </div>
    </div>
  </div>
</template>
