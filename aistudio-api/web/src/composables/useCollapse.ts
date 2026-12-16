import { onMounted, ref } from 'vue'

/**
 * 卡片折叠状态（存 localStorage，刷新后保持）。
 *
 * 用法：
 *   const { collapsed, toggle } = useCollapse('thinking')
 *   <div @click="toggle">…<ChevronDown /></div>
 *   <div v-show="!collapsed">…</div>
 */
export function useCollapse(key: string) {
  const storageKey = `aistudio.collapse.${key}`
  const collapsed = ref(false)

  onMounted(() => {
    try {
      collapsed.value = localStorage.getItem(storageKey) === '1'
    } catch {
      // 隐私模式写不了，忽略
    }
  })

  function toggle() {
    collapsed.value = !collapsed.value
    try {
      localStorage.setItem(storageKey, collapsed.value ? '1' : '0')
    } catch {
      // 忽略
    }
  }

  return { collapsed, toggle }
}
