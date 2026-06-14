<template>
  <el-dialog v-model="visible" title="预约挂号" width="460px">
    <el-form label-width="80px">
      <el-form-item label="医生">
        <el-input :value="doctor?.name" disabled />
      </el-form-item>
      <el-form-item label="科室">
        <el-input :value="doctor?.title" disabled />
      </el-form-item>
      <el-form-item label="预约类型">
        <el-radio-group v-model="form.is_urgent">
          <el-radio :label="0">普通预约</el-radio>
          <el-radio :label="1">紧急预约</el-radio>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="预约时间">
        <el-date-picker v-model="form.appoint_time" type="datetime"
          placeholder="选择就诊时间" style="width: 100%" />
      </el-form-item>
      <el-form-item label="病因">
        <el-input v-model="form.cause" type="textarea" :rows="3" placeholder="简述症状" />
      </el-form-item>
      <el-alert
        :type="form.is_urgent ? 'error' : 'info'" :closable="false"
        :title="form.is_urgent
          ? '紧急预约：用于急需就诊的情况，不受每日限额与提前天数限制。'
          : '普通预约规则：需至少提前 3 天，每位医生每天限 5 位。'" />
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="loading" @click="submit">确认预约</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { appointmentApi, patientApi } from '../../api'

const visible = ref(false)
const loading = ref(false)
const doctor = ref(null)
const form = reactive({ appoint_time: null, cause: '', is_urgent: 0 })

async function open(doc) {
  doctor.value = doc
  form.appoint_time = null
  form.cause = ''
  form.is_urgent = 0
  visible.value = true
}

async function submit() {
  loading.value = true
  try {
    const me = await patientApi.myProfile()
    await appointmentApi.create({
      patient_id: me.id,
      doctor_id: doctor.value.id,
      cause: form.cause,
      appoint_time: form.appoint_time,
      is_urgent: form.is_urgent,
    })
    ElMessage.success(form.is_urgent ? '紧急预约成功' : '预约成功')
    visible.value = false
    emit('booked')
  } catch (e) {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

const emit = defineEmits(['booked'])
defineExpose({ open })
</script>
