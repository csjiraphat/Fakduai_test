import { reactive } from 'vue'

export interface NotifyState {
  show: boolean
  text: string
  color: 'success' | 'error'
}

const state = reactive<NotifyState>({
  show: false,
  text: '',
  color: 'success',
})

export function useNotify() {
  function success(text: string): void {
    state.text = text
    state.color = 'success'
    state.show = true
  }

  function error(text: string): void {
    state.text = text
    state.color = 'error'
    state.show = true
  }

  return { state, success, error }
}
