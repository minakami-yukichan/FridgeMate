<template>
  <view class="add-container">
    <view class="form-card">
      
      <view class="form-item">
        <text class="label">{{ $t('inventory.add.labelName') }} <text class="required">*</text></text>
        <input
          class="input"
          type="text"
          v-model="form.ingredient_name"
          :placeholder="$t('inventory.add.placeholderName')" 
          :class="{'input-error': fieldErrors.ingredient_name}"
        />
        <text class="error-tip" v-if="fieldErrors.ingredient_name">{{ fieldErrors.ingredient_name }}</text>
      </view>

      <view class="form-item">
        <text class="label">{{ $t('inventory.add.labelCategory') }} <text class="required">*</text></text>
        <!-- Using a simple picker for categories -->
        <picker :range="categories" :value="categoryIndex" @change="onCategoryChange">
          <view class="picker-view">
            <text :class="{'placeholder': categoryIndex === -1}">
              {{ categoryIndex === -1 ? $t('inventory.add.placeholderCategory') : categories[categoryIndex] }}
            </text>
            <text class="arrow">></text>
          </view>
        </picker>
      </view>

      <view class="form-row">
        <view class="form-item half">
          <text class="label">{{ $t('inventory.add.labelQuantity') }} <text class="required">*</text></text>
          <input
            class="input"
            type="number"
            v-model="form.quantity"
            :placeholder="$t('inventory.add.placeholderQuantity')" 
            :class="{'input-error': fieldErrors.quantity}"
          />
          <text class="error-tip" v-if="fieldErrors.quantity">{{ fieldErrors.quantity }}</text>
        </view>
        <view class="form-item half">
          <text class="label">{{ $t('inventory.add.labelUnit') }} <text class="required">*</text></text>
          <input
            class="input"
            type="text"
            v-model="form.unit"
            :placeholder="$t('inventory.add.placeholderUnit')"
          />
        </view>
      </view>

      <view class="form-item">
        <text class="label">{{ $t('inventory.add.labelPurchaseDate') }}</text>
        <picker mode="date" :value="form.purchase_date" @change="onPurchaseDateChange">
          <view class="picker-view">
            <text :class="{'placeholder': !form.purchase_date}">
              {{ form.purchase_date ? form.purchase_date : $t('inventory.add.placeholderPurchaseDate') }}
            </text>
            <text class="arrow">></text>
          </view>
        </picker>
      </view>

      <view class="form-item">
        <text class="label">{{ $t('inventory.add.labelExpiryDate') }}</text>
        <picker mode="date" :value="form.expiry_date" @change="onDateChange">
          <view class="picker-view">
            <text :class="{'placeholder': !form.expiry_date}">
              {{ form.expiry_date ? form.expiry_date : $t('inventory.add.placeholderExpiryDate') }}
            </text>
            <text class="arrow">></text>
          </view>
        </picker>
      </view>
      
      <view class="form-item">
        <text class="label">{{ $t('inventory.add.labelNotes') }}</text>
        <textarea
          class="textarea"
          v-model="form.notes"
          :placeholder="$t('inventory.add.placeholderNotes')"
          auto-height
        />
      </view>

      <view class="global-error" v-if="globalError">
        <text>⚠️ {{ globalError }}</text>
      </view>
    </view>

    <button class="submit-btn" :loading="submitting" @click="handleSubmit">
      {{ $t('inventory.add.btnSave') }}
    </button>
  </view>
</template>

<script setup>
import { reactive, ref, computed } from 'vue';
import { onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import i18n from '../../i18n/index';
import http from '../../utils/request';

const { t } = useI18n();
const categories = computed(() => {
  const locale = i18n.global.locale.value;
  const msgs = i18n.global.getLocaleMessage(locale);
  const cats = msgs?.inventory?.add?.categories;
  return Array.isArray(cats) ? cats : [];
});
const categoryIndex = ref(-1);
const submitting = ref(false);
const globalError = ref('');
const fieldErrors = reactive({
  ingredient_name: '',
  quantity: '',
  category: '',
  unit: ''
});

const form = reactive({
  ingredient_name: '',
  ingredient_category: '',
  quantity: '',
  unit: '',
  purchase_date: '',
  expiry_date: '',
  notes: ''
});

const onCategoryChange = (e) => {
  categoryIndex.value = e.detail.value;
  const cats = categories.value;
  form.ingredient_category = cats[categoryIndex.value];
};

const onDateChange = (e) => {
  form.expiry_date = e.detail.value;
};

const onPurchaseDateChange = (e) => {
  form.purchase_date = e.detail.value;
};

const handleSubmit = async () => {
  // Reset errors
  globalError.value = '';
  Object.keys(fieldErrors).forEach(k => fieldErrors[k] = '');

  let hasError = false;
  if (!form.ingredient_name) {
    fieldErrors.ingredient_name = t('inventory.add.errorNameRequired');
    hasError = true;
  }
  if (categoryIndex.value === -1) {
    fieldErrors.category = t('inventory.add.errorCategoryRequired');
    hasError = true;
  }
  if (!form.quantity || isNaN(parseFloat(form.quantity))) {
    fieldErrors.quantity = t('inventory.add.errorQuantityRequired');
    hasError = true;
  }
  if (!form.unit) {
    fieldErrors.unit = t('inventory.add.errorUnitRequired');
    hasError = true;
  }

  if (hasError) return;

  const payload = {
    ingredient_name: form.ingredient_name,
    ingredient_category: form.ingredient_category,
    quantity: parseFloat(form.quantity),
    unit: form.unit
  };

  if (form.purchase_date) payload.purchase_date = form.purchase_date;
  if (form.expiry_date) payload.expiry_date = form.expiry_date;
  if (form.notes) payload.notes = form.notes;

  try {
    submitting.value = true;
    await http.post('/api/inventory/add', payload);
    uni.showToast({ title: t('inventory.add.toastSuccess'), icon: 'success' });

    setTimeout(() => {
      uni.navigateBack();
    }, 1000);
  } catch (err) {
    globalError.value = err.message || t('inventory.add.errorSaveFailed');
  } finally {
    submitting.value = false;
  }
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.inventoryAdd') });
});
</script>

<style lang="scss" scoped>
.add-container {
  min-height: 100vh;
  background-color: $uni-bg-color-grey;
  padding: 20px;
}

.form-card {
  background-color: #fff;
  border-radius: 16px;
  padding: 20px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.03);
  margin-bottom: 30px;

  .global-error {
    margin-top: 10px;
    padding: 10px;
    background-color: #fff1f0;
    border: 1px solid #ffa39e;
    border-radius: 8px;
    font-size: 13px;
    color: $uni-color-error;
  }
}

.form-row {
  display: flex;
  gap: 16px;
  
  .half {
    flex: 1;
  }
}

.form-item {
  margin-bottom: 24px;

  .label {
    display: block;
    font-size: 14px;
    font-weight: 600;
    color: #333;
    margin-bottom: 8px;

    .required {
      color: $uni-color-error;
      margin-left: 4px;
    }
  }

  .input, .picker-view, .textarea {
    width: 100%;
    background-color: #f8f9fa;
    border: 1px solid #edf2f7;
    border-radius: 8px;
    padding: 0 16px;
    font-size: 15px;
    color: #333;
    box-sizing: border-box;

    &.input-error {
      border-color: $uni-color-error;
      background-color: #fff1f0;
    }
  }

  .error-tip {
    font-size: 12px;
    color: $uni-color-error;
    margin-top: 4px;
    display: block;
    animation: fadeIn 0.3s ease;
  }

  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
  }

  .input, .picker-view {
    height: 48px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }

  .textarea {
    padding: 12px 16px;
    min-height: 80px;
  }

  .placeholder {
    color: #c0c4cc;
  }

  .arrow {
    color: #c0c4cc;
    font-size: 16px;
  }
}

.submit-btn {
  width: 100%;
  height: 50px;
  line-height: 50px;
  background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
  color: #ffffff;
  font-size: 16px;
  font-weight: 600;
  border-radius: 25px;
  border: none;
  box-shadow: 0 6px 16px rgba(255, 107, 107, 0.3);

  &:active {
    transform: scale(0.98);
  }
}
</style>
