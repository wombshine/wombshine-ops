import { createRouter, createWebHistory } from 'vue-router'

const page = (name) => () => import(`./pages/${name}.vue`)

export const routes = [
  { path: '/', name: 'home', component: page('Home'), meta: { title: 'Wombshine operations' } },
  { path: '/delivery', name: 'delivery', component: page('Delivery'), meta: { title: 'A delivery arrived', help: 'receiving' } },
  { path: '/mix', name: 'mix', component: page('Mix'), meta: { title: 'We mixed powder', help: 'mixing' } },
  { path: '/order-truffles', name: 'order-truffles', component: page('OrderTruffles'), meta: { title: 'Order truffles', help: 'commissioning' } },
  { path: '/truffles-arrived', name: 'truffles-arrived', component: page('TrufflesArrived'), meta: { title: 'Truffles arrived', help: 'truffles-arrive' } },
  { path: '/pack', name: 'pack', component: page('Pack'), meta: { title: 'We packed boxes', help: 'assembling-boxes' } },
  { path: '/posted', name: 'posted', component: page('Posted'), meta: { title: 'After posting', help: 'posting-an-order' } },
  { path: '/market', name: 'market', component: page('Market'), meta: { title: 'Markets', help: 'keeping-stock-true' } },
  { path: '/count', name: 'count', component: page('Count'), meta: { title: 'Count or throw away', help: 'keeping-stock-true' } },
  { path: '/need', name: 'need', component: page('Need'), meta: { title: 'What do we need?', help: 'planning' } },
  { path: '/recent', name: 'recent', component: page('Recent'), meta: { title: 'Recent and undo' } },
  { path: '/labels', name: 'labels', component: page('Labels'), meta: { title: 'Print labels' } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory('/ops'), routes })
router.afterEach((to) => { document.title = to.meta.title || 'Wombshine operations' })
export default router
