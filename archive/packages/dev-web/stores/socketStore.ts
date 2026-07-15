/**
 * Tujuan: Manajemen state global untuk koneksi WebSocket menggunakan Pinia.
 * Masalah: Status koneksi, log real-time, dan progres proses harus dapat diakses oleh berbagai komponen secara bersamaan.
 * Solusi: Store useSocketStore yang mengelola instance WebSocket, buffer log, dan feedback status proses untuk mode dev maupun client.
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { toast } from 'vue-sonner'

export const useSocketStore = defineStore('socket', () => {
  // Connection State
  const isConnected = ref(false)
  const isConnecting = ref(false)
  
  // Active WebSocket instance
  let socket: WebSocket | null = null

  // Logs buffer for Developer Mode
  const logs = ref<string[]>([])
  
  // Status state for global jobs
  const jobs = ref<Record<string, any>>({})
  
  // Last update timestamp to trigger observers
  const lastUpdate = ref(Date.now())

  // --- ACTIONS ---

  function connectToJobs() {
    if (socket) {
      disconnect()
    }
    
    isConnecting.value = true
    
    // Use the backend global jobs WebSocket endpoint
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    // main.py uses /ws/jobs
    const baseUrl = import.meta.env.VITE_API_BASE_URL?.replace('http', 'ws') || `${protocol}//${window.location.host}/api`
    const wsUrl = `${baseUrl.replace('/api', '')}/ws/jobs`;
    
    console.log(`🔌 Connecting to Job WebSocket: ${wsUrl}`)
    
    socket = new WebSocket(wsUrl)
    
    socket.onopen = () => {
      isConnected.value = true
      isConnecting.value = false
      toast.success('Real-time connection established')
    }
    
    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        
        if (data.type === 'snapshot') {
          const newJobs: Record<string, any> = {}
          data.jobs.forEach((job: any) => {
            newJobs[job.id] = job
          })
          jobs.value = newJobs
        } else if (data.type === 'job_progress' || data.type === 'job_created' || data.type === 'job_finished' || data.type === 'job_failed') {
          const jobId = data.job_id || data.job?.id
          if (jobId) {
            const existingJob = jobs.value[jobId] || {}
            jobs.value[jobId] = {
              ...existingJob,
              ...(data.job || data),
              updated_at: new Date().toISOString()
            }
          }
        }
        
        lastUpdate.value = Date.now()
      } catch (e) {
        console.error('Failed to parse status JSON', e)
      }
    }
    
    socket.onclose = () => {
      isConnected.value = false
      isConnecting.value = false
      // toast.error('Real-time connection lost')
    }
    
    socket.onerror = (error) => {
      console.error('WebSocket Error:', error)
      isConnecting.value = false
    }
  }

  function disconnect() {
    if (socket) {
      socket.close()
      socket = null
    }
    isConnected.value = false
    logs.value = []
    jobs.value = {}
  }
  
  function clearLogs() {
    logs.value = []
  }

  return {
    isConnected,
    isConnecting,
    logs,
    jobs,
    lastUpdate,
    connectToJobs,
    disconnect,
    clearLogs
  }
})
