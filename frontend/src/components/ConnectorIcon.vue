<template>
  <span class="connector-icon" :style="{ background: softColor, color: color }" aria-hidden="true">
    <component :is="icon" :size="size" :stroke-width="1.9" />
  </span>
</template>

<script setup>
import { computed } from 'vue'
import {
  Braces, Cloud, Cpu, Database, FileSpreadsheet, FileText, HardDrive, RadioTower, Table2, Users, WalletCards, Webhook, Workflow,
} from 'lucide-vue-next'

const props = defineProps({
  iconKey: { type: String, default: 'database' },
  color: { type: String, default: '#2038F5' },
  size: { type: Number, default: 21 },
})
const icons = {
  database: Database, api: Braces, sheet: Table2, users: Users, cloud: Cloud, stream: RadioTower,
  cpu: Cpu, wallet: WalletCards, file: FileText, csv: FileSpreadsheet, webhook: Webhook, workflow: Workflow, storage: HardDrive,
}
const icon = computed(() => icons[props.iconKey] || Database)
const softColor = computed(() => `${props.color}16`)
</script>
