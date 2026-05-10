<template>
  <view class="page">
    <view class="card">
      <text class="label">{{ $t('privateRecipe.add.labelRecipeName') }} <text class="req">*</text></text>
      <input class="input" v-model="form.recipe_name" :placeholder="$t('privateRecipe.add.placeholderRecipeName')" />

      <text class="label">{{ $t('privateRecipe.add.labelCuisine') }}</text>
      <input class="input" v-model="form.cuisine_type" :placeholder="$t('privateRecipe.add.placeholderCuisine')" />

      <text class="label">{{ $t('privateRecipe.add.labelFlavor') }}</text>
      <input class="input" v-model="form.flavor_type" :placeholder="$t('privateRecipe.add.placeholderFlavor')" />

      <view class="row2">
        <view class="half">
          <text class="label">{{ $t('privateRecipe.add.labelCookingTime') }}</text>
          <input class="input" type="number" v-model="form.cooking_time" :placeholder="$t('privateRecipe.add.placeholderCookingTime')" />
        </view>
        <view class="half">
          <text class="label">{{ $t('privateRecipe.add.labelDifficulty') }}</text>
          <picker :range="levels" :value="levelIndex" @change="onLevel">
            <view class="picker">{{ levels[levelIndex] }}</view>
          </picker>
        </view>
      </view>

      <text class="label">{{ $t('privateRecipe.add.labelNotes') }}</text>
      <textarea class="area" v-model="form.notes" :placeholder="$t('privateRecipe.add.placeholderNotes')" />

      <view class="block-head">
        <text class="block-title">{{ $t('privateRecipe.add.ingredientsTitle') }}</text>
        <text class="link" @click="addIng">{{ $t('privateRecipe.add.btnAddIngredient') }}</text>
      </view>
      <view class="ing-row" v-for="(ing, idx) in ingredients" :key="'i' + idx">
        <input class="in3" v-model="ing.name" :placeholder="$t('privateRecipe.add.placeholderIngredientName')" />
        <input class="in3 sm" type="digit" v-model="ing.quantity" :placeholder="$t('privateRecipe.add.placeholderQuantity')" />
        <input class="in3 sm" v-model="ing.unit" :placeholder="$t('privateRecipe.add.placeholderUnit')" />
        <text class="del" @click="removeIng(idx)">✕</text>
      </view>

      <view class="block-head">
        <text class="block-title">{{ $t('privateRecipe.add.stepsTitle') }}</text>
        <text class="link" @click="addStep">{{ $t('privateRecipe.add.btnAddStep') }}</text>
      </view>
      <view class="step-row" v-for="(st, idx) in steps" :key="'s' + idx">
        <text class="step-no">{{ idx + 1 }}</text>
        <textarea class="step-ta" v-model="st.description" auto-height :placeholder="$t('privateRecipe.add.placeholderStep')" />
        <text class="del" @click="removeStep(idx)">✕</text>
      </view>

      <button class="submit" :loading="saving" @click="submit">{{ editId ? $t('privateRecipe.add.btnSaveEdit') : $t('privateRecipe.add.btnSaveNew') }}</button>
    </view>
  </view>
</template>

<script setup>
import { reactive, ref, computed } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';

const { t } = useI18n();

const editId = ref('');
const saving = ref(false);
const levelIndex = ref(0);
const levels = computed(() => [
  t('privateRecipe.add.levelEasy'),
  t('privateRecipe.add.levelMedium'),
  t('privateRecipe.add.levelHard')
]);

const form = reactive({
  recipe_name: '',
  cuisine_type: '',
  flavor_type: '',
  cooking_time: '',
  notes: ''
});

const ingredients = ref([{ name: '', quantity: '', unit: '' }]);
const steps = ref([{ description: '' }]);

const onLevel = (e) => {
  levelIndex.value = Number(e.detail.value);
};

const addIng = () => {
  ingredients.value.push({ name: '', quantity: '', unit: '' });
};

const removeIng = (idx) => {
  if (ingredients.value.length <= 1) return;
  ingredients.value.splice(idx, 1);
};

const addStep = () => {
  steps.value.push({ description: '' });
};

const removeStep = (idx) => {
  if (steps.value.length <= 1) return;
  steps.value.splice(idx, 1);
};

const buildPayload = () => {
  const ings = ingredients.value
    .map((x) => ({
      name: (x.name || '').trim(),
      quantity: parseFloat(x.quantity),
      unit: (x.unit || '').trim()
    }))
    .filter((x) => x.name && x.unit && !Number.isNaN(x.quantity) && x.quantity > 0);

  const sts = steps.value
    .map((x) => (x.description || '').trim())
    .filter(Boolean)
    .map((desc, i) => ({ step: i + 1, description: desc }));

  const payload = {
    recipe_name: form.recipe_name.trim(),
    ingredient_list: ings,
    cooking_steps: sts
  };
  if (form.cuisine_type.trim()) payload.cuisine_type = form.cuisine_type.trim();
  if (form.flavor_type.trim()) payload.flavor_type = form.flavor_type.trim();
  const time = parseInt(form.cooking_time, 10);
  if (!Number.isNaN(time) && time > 0) payload.cooking_time = time;
  payload.difficulty_level = levels.value[levelIndex.value];
  if (form.notes.trim()) payload.notes = form.notes.trim();
  return payload;
};

const submit = async () => {
  if (!form.recipe_name.trim()) {
    uni.showToast({ title: t('privateRecipe.add.errorEmptyName'), icon: 'none' });
    return;
  }
  const payload = buildPayload();
  saving.value = true;
  try {
    if (editId.value) {
      await http.put(`/api/private-recipe/${editId.value}`, payload);
      uni.showToast({ title: t('privateRecipe.add.toastSaveEdit'), icon: 'success' });
      setTimeout(() => {
        uni.redirectTo({ url: `/pages/private-recipe/detail?id=${editId.value}` });
      }, 400);
    } else {
      const res = await http.post('/api/private-recipe', payload);
      uni.showToast({ title: t('privateRecipe.add.toastCreateNew'), icon: 'success' });
      setTimeout(() => {
        uni.redirectTo({ url: `/pages/private-recipe/detail?id=${res.private_recipe_id}` });
      }, 400);
    }
  } catch (e) {
    console.error(e);
  } finally {
    saving.value = false;
  }
};

const fillFromDetail = (d) => {
  form.recipe_name = d.recipe_name || '';
  form.cuisine_type = d.cuisine_type || '';
  form.flavor_type = d.flavor_type || '';
  form.cooking_time = d.cooking_time != null ? String(d.cooking_time) : '';
  form.notes = d.notes || '';
  const li = levels.value.indexOf(d.difficulty_level);
  levelIndex.value = li >= 0 ? li : 0;

  if (d.ingredient_list?.length) {
    ingredients.value = d.ingredient_list.map((x) => ({
      name: x.name,
      quantity: String(x.quantity),
      unit: x.unit
    }));
  }
  if (d.cooking_steps?.length) {
    steps.value = d.cooking_steps.map((x) => ({ description: x.description }));
  }
};

onLoad(async (options) => {
  if (options.id) {
    editId.value = options.id;
    try {
      const d = await http.get(`/api/private-recipe/${options.id}`);
      fillFromDetail(d);
    } catch (e) {
      console.error(e);
    }
  }
});

onShow(() => {
  uni.setNavigationBarTitle({ title: editId.value ? t('nav.privateRecipeEdit') : t('nav.privateRecipeAdd') });
});
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background: #f5f6f8;
  padding: 16px;
  padding-bottom: 40px;
}

.card {
  background: #fff;
  border-radius: 16px;
  padding: 18px;
  border: 1px solid #edf2f7;
}

.label {
  display: block;
  font-size: 13px;
  font-weight: 600;
  color: #4a5568;
  margin: 12px 0 6px;
}

.req {
  color: #ff3b30;
}

.input {
  width: 100%;
  height: 44px;
  background: #f7fafc;
  border: 1px solid #edf2f7;
  border-radius: 10px;
  padding: 0 12px;
  font-size: 14px;
  box-sizing: border-box;
}

.row2 {
  display: flex;
  gap: 12px;
}

.half {
  flex: 1;
}

.picker {
  height: 44px;
  line-height: 44px;
  background: #f7fafc;
  border: 1px solid #edf2f7;
  border-radius: 10px;
  padding: 0 12px;
  font-size: 14px;
}

.area {
  width: 100%;
  min-height: 80px;
  background: #f7fafc;
  border: 1px solid #edf2f7;
  border-radius: 10px;
  padding: 10px 12px;
  font-size: 14px;
  box-sizing: border-box;
}

.block-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 18px;
  margin-bottom: 8px;
}

.block-title {
  font-size: 15px;
  font-weight: bold;
  color: #2d3748;
}

.link {
  font-size: 13px;
  color: #ff6b6b;
}

.ing-row {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.in3 {
  flex: 1;
  height: 40px;
  background: #f7fafc;
  border: 1px solid #edf2f7;
  border-radius: 8px;
  padding: 0 8px;
  font-size: 13px;
  box-sizing: border-box;
}

.in3.sm {
  flex: 0 0 72px;
}

.del {
  color: #a0aec0;
  padding: 0 4px;
  font-size: 16px;
}

.step-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 10px;
}

.step-no {
  width: 22px;
  text-align: center;
  font-weight: bold;
  color: #ff6b6b;
  padding-top: 6px;
}

.step-ta {
  flex: 1;
  min-height: 48px;
  background: #f7fafc;
  border: 1px solid #edf2f7;
  border-radius: 8px;
  padding: 8px 10px;
  font-size: 14px;
  box-sizing: border-box;
}

.submit {
  margin-top: 22px;
  width: 100%;
  height: 48px;
  line-height: 48px;
  border-radius: 24px;
  background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
  color: #fff;
  font-size: 16px;
  font-weight: bold;
  border: none;
}
</style>
