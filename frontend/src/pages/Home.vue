<template>
  <div class="space-y-4">
    <p class="text-base text-ink-gray-7">Hello{{ name ? ', ' + name : '' }}. What happened?</p>

    <nav class="space-y-3" aria-label="Jobs">
      <div v-for="g in groups" :key="g.title">
        <h2 class="mb-2 text-sm font-semibold uppercase tracking-wide text-ink-gray-5">{{ g.title }}</h2>
        <div class="grid grid-cols-2 gap-2">
          <router-link v-for="j in g.jobs" :key="j.to" :to="j.to"
            class="flex min-h-[4rem] items-center rounded-xl border border-outline-gray-1 bg-white px-3 py-3 text-base font-semibold text-ink-gray-9 shadow-sm active:bg-surface-gray-2">
            {{ j.label }}
          </router-link>
        </div>
      </div>
    </nav>

    <Problem :message="error" />
    <p v-if="!h && !error" class="text-sm text-ink-gray-6">Checking stock…</p>

    <template v-if="h">
      <h2 class="pt-2 text-sm font-semibold uppercase tracking-wide text-ink-gray-5">The Monday check</h2>

      <Section v-if="attention" title="Needs attention">
        <ul class="space-y-2 text-base">
          <li v-for="d in h.attention.drafts" :key="d.name">
            <a :href="d.url" class="text-ink-blue-7 underline">{{ d.doctype }} {{ d.name }}</a> is a draft since {{ fmt.date(d.since) }}: submit or delete it.
          </li>
          <li v-for="w in h.attention.wip" :key="w.item_code">{{ fmt.qty(w.qty) }} {{ w.item_name }} is stuck in Work In Progress.</li>
          <li v-for="b in h.expired" :key="b.batch">{{ b.item_name }} batch {{ b.batch }} ({{ fmt.qty(b.qty) }}, {{ b.place }}) is past its best-before:
            <router-link to="/count" class="text-ink-blue-7 underline">throw it away</router-link>.</li>
        </ul>
      </Section>

      <Section title="Ready to sell">
        <ul class="space-y-1 text-base">
          <li v-for="r in h.ready" :key="r.item_code" class="flex justify-between gap-2">
            <span>{{ r.item_name }}</span>
            <span class="tabular-nums" :class="r.qty ? 'text-ink-gray-9' : 'text-ink-red-7'">
              {{ fmt.qty(r.qty) }}<span v-if="r.at_market" class="text-ink-gray-6"> (+{{ fmt.qty(r.at_market) }} at a market)</span><span v-if="r.best_before" class="text-ink-gray-6">, use by {{ fmt.date(r.best_before) }}</span>
            </span>
          </li>
        </ul>
      </Section>

      <Section v-if="h.use_first.length" title="Use first (best-before within 30 days)">
        <ul class="space-y-1 text-base">
          <li v-for="b in h.use_first" :key="b.batch + b.place">{{ b.item_name }}: {{ fmt.qty(b.qty) }} in {{ b.place }}, by {{ fmt.date(b.best_before) }}</li>
        </ul>
      </Section>

      <Section title="At the chocolatiers">
        <p v-if="!h.chocolatiers.length" class="text-base text-ink-gray-6">Nothing owed.</p>
        <ul class="space-y-1 text-base">
          <li v-for="o in h.chocolatiers" :key="o.name">
            {{ o.chocolatier }}: {{ fmt.qty(o.pending) }} {{ o.items.map((i) => i.item_name).join(', ') }} due {{ fmt.date(o.wanted_by) }}<span v-if="o.late" class="font-semibold text-ink-red-7"> (late)</span>; holds {{ fmt.qty(o.powder_held) }} g powder
          </li>
        </ul>
      </Section>

      <Section title="On the way">
        <p v-if="!h.on_the_way.length" class="text-base text-ink-gray-6">No deliveries expected.</p>
        <ul class="space-y-1 text-base">
          <li v-for="o in h.on_the_way" :key="o.name">
            <a :href="o.url" class="underline">{{ o.supplier }}</a>, due {{ fmt.date(o.due) }}<span v-if="o.late" class="font-semibold text-ink-red-7"> (late, chase it)</span>
          </li>
        </ul>
      </Section>

      <Section v-if="h.at_market.length" title="Away at a market">
        <ul class="space-y-1 text-base"><li v-for="m in h.at_market" :key="m.item_code">{{ fmt.qty(m.qty) }} {{ m.item_name }}</li></ul>
      </Section>

      <Section v-if="h.shopping.length" title="Shopping list">
        <ul class="space-y-1 text-base">
          <li v-for="(s, i) in h.shopping" :key="i">
            <template v-if="s.item_code">{{ s.item_name }} ({{ fmt.qty(s.have) }} left){{ s.supplier ? ', from ' + s.supplier : '' }}</template>
            <a v-else :href="s.url" class="underline">Material Request {{ s.material_request }}</a>
          </li>
        </ul>
      </Section>
    </template>
  </div>
</template>
<script setup>
import { computed, onMounted, ref } from 'vue'
import Section from '@/components/Section.vue'
import Problem from '@/components/Problem.vue'
import { boot, get } from '@/lib/api.js'
import * as fmt from '@/lib/format.js'

const groups = [
  { title: 'Make and receive', jobs: [
    { to: '/delivery', label: 'A delivery arrived' }, { to: '/mix', label: 'We mixed powder' },
    { to: '/order-truffles', label: 'Order truffles' }, { to: '/truffles-arrived', label: 'Truffles arrived' },
    { to: '/pack', label: 'We packed boxes' }, { to: '/labels', label: 'Print labels' } ] },
  { title: 'What we used', jobs: [
    { to: '/posted', label: 'After posting' }, { to: '/market', label: 'Markets' },
    { to: '/count', label: 'Count or throw away' } ] },
  { title: 'Plan and check', jobs: [ { to: '/need', label: 'What do we need?' }, { to: '/recent', label: 'Recent and undo' } ] },
]
const name = (boot.user && boot.user.first_name) || ''
const h = ref(null)
const error = ref('')
const attention = computed(() => h.value && (h.value.attention.drafts.length || h.value.attention.wip.length || h.value.expired.length))
onMounted(async () => {
  try { h.value = await get('home.get_home') } catch (e) { error.value = e.message }
})
</script>
