import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: HomeView },
    { path: '/subject/:id', component: () => import('../views/SubjectView.vue'), props: true },
  ],
})

export default router
