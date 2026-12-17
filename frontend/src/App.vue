<script setup lang="ts">
import { ref } from 'vue'
import CreateParcelForm from '@/components/CreateParcelForm.vue'
import ParcelTable from '@/components/ParcelTable.vue'
import { useNotify } from '@/composables/useNotify'

const { state: notifyState } = useNotify()
const tableRef = ref<InstanceType<typeof ParcelTable> | null>(null)
const createDialogOpen = ref(false)

function onParcelCreated(): void {
  tableRef.value?.resetAndReload()
}
</script>

<template>
  <v-app>
    <v-app-bar color="primary" density="comfortable">
      <v-app-bar-title>Mini Parcel &amp; Status Tracker</v-app-bar-title>
    </v-app-bar>

    <v-main class="bg-grey-lighten-4">
      <v-container class="py-4 py-sm-6">
        <ParcelTable ref="tableRef" @create="createDialogOpen = true" />
        <CreateParcelForm
          v-model="createDialogOpen"
          @created="onParcelCreated"
        />
      </v-container>
    </v-main>

    <v-snackbar
      v-model="notifyState.show"
      :color="notifyState.color"
      :timeout="4000"
      location="bottom right"
    >
      {{ notifyState.text }}
    </v-snackbar>
  </v-app>
</template>
