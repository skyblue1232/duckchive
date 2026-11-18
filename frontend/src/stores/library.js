import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '../api/client'
import { conflictIds } from '../lib/format'

/** 코스 피드 + 내 계획 + 뱃지 */
export const useLibraryStore = defineStore('library', () => {
  const courses = ref([])
  const categories = ref([])
  const plans = ref([])
  const badges = ref({})
  const loading = ref({ courses: false, plans: false })
  const error = ref('')

  async function loadCourses(q = {}) {
    loading.value.courses = true
    try {
      const r = await api.courses(q)
      courses.value = r.courses
      categories.value = r.categories
      error.value = ''
    } catch (e) {
      error.value = e.message
    } finally {
      loading.value.courses = false
    }
  }
  async function loadPlans() {
    loading.value.plans = true
    try {
      plans.value = (await api.plans()).plans
      badges.value = (await api.badges()).badges
      error.value = ''
    } catch (e) {
      error.value = e.message
    } finally {
      loading.value.plans = false
    }
  }
  function upsertPlan(p) {
    const i = plans.value.findIndex((x) => x.id === p.id)
    if (i >= 0) plans.value[i] = p
    else plans.value.push(p)
  }
  function removePlan(id) {
    plans.value = plans.value.filter((p) => p.id !== id)
  }
  const conflicts = computed(() => conflictIds(plans.value))
  const sortedPlans = computed(() => [...plans.value].sort((a, b) => (a.visit_date + (a.start_time || '')).localeCompare(b.visit_date + (b.start_time || ''))))
  const completedPlans = computed(() => plans.value.filter((p) => p.progress.origin_complete || p.progress.personal_complete))
  const activePlans = computed(() => sortedPlans.value.filter((p) => !(p.progress.origin_complete || p.progress.personal_complete)))
  return { courses, categories, plans, badges, loading, error, loadCourses, loadPlans, upsertPlan, removePlan, conflicts, sortedPlans, completedPlans, activePlans }
})
