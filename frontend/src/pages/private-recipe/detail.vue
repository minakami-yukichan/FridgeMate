<template>
  <view class="recipe-detail-container">
    <view v-if="loading" class="loading-state">
      <text>{{ $t('common.loading') }}</text>
    </view>

    <view v-else-if="recipe" class="content">
      <view class="image-wrapper">
        <image class="main-image" :src="getRecipeImage(recipe.recipe_name, recipe.image_url)" mode="aspectFill" />
        <view class="private-banner">
          <text class="private-banner-text">{{ $t('privateRecipe.detail.privateBanner') }}</text>
        </view>
      </view>

      <view class="detail-card">
        <view class="title-row">
          <text class="recipe-title">{{ recipe.recipe_name }}</text>
          <view class="match-badge" v-if="passedMatchRate > 0">
            <text class="num">{{ (passedMatchRate * 100).toFixed(0) }}%</text>
            <text class="lbl">{{ $t('privateRecipe.detail.matchLabel') }}</text>
          </view>
        </view>

        <view class="meta-row">
          <text class="meta-tag" v-if="recipe.cooking_time">⏱ {{ recipe.cooking_time }}{{ $t('privateRecipe.detail.minUnit') }}</text>
          <text class="meta-tag" v-else>⏱ —</text>
          <text class="meta-tag">🔥 {{ recipe.difficulty_level || t('privateRecipe.detail.levelDefaultEasy') }}</text>
          <text class="meta-tag" v-if="recipe.cuisine_type">🍜 {{ recipe.cuisine_type }}</text>
          <text class="meta-tag" v-if="recipe.flavor_type">👅 {{ recipe.flavor_type }}</text>
        </view>

        <view class="toolbar-row">
          <text class="tool-link" @click="goEdit">{{ $t('privateRecipe.detail.btnEdit') }}</text>
          <text class="tool-link danger" @click="remove">{{ $t('privateRecipe.detail.btnDelete') }}</text>
        </view>

        <view v-if="recipe.notes" class="notes-box">
          <text class="notes-label">{{ $t('privateRecipe.detail.notesLabel') }}</text>
          <text class="notes-body">{{ recipe.notes }}</text>
        </view>

        <view class="section">
          <view class="section-header">
            <text class="title">{{ $t('privateRecipe.detail.ingredientsTitle') }}</text>
            <text class="sub">{{ $t('privateRecipe.detail.ingredientsCount', { count: (recipe.ingredient_list || []).length }) }}</text>
          </view>
          <view class="ingredient-list" v-if="recipe.ingredient_list?.length">
            <view
              class="ingredient-item"
              v-for="(ing, idx) in recipe.ingredient_list"
              :key="idx"
              :class="{ missing: isIngredientShort(ing) }"
            >
              <view class="left-info">
                <text class="bullet">•</text>
                <view class="name-box">
                  <text class="name">{{ ing.name }}</text>
                  <text class="inventory-indicator" :class="{ have: !isIngredientShort(ing) }">
                    {{ $t('privateRecipe.detail.currentInventory', { inventory: getInventoryDisplay(ing) }) }}
                  </text>
                </view>
              </view>
              <view class="right-actions">
                <text class="quantity">{{ ing.quantity }}{{ ing.unit }}</text>
                <text class="status-indicator" v-if="isIngredientShort(ing)">{{ ingredientShortLabel(ing) }}</text>
                <view
                  class="add-to-cart-btn"
                  :class="{ loading: addingToCart[idx] }"
                  @click.stop="addToShoppingList(ing, idx)"
                >
                  <text class="add-to-cart-text">{{ addingToCart[idx] ? '…' : $t('privateRecipe.detail.btnAddToShoppingList') }}</text>
                </view>
              </view>
            </view>
          </view>
          <view v-else class="empty-ingredients">{{ $t('privateRecipe.detail.emptyIngredients') }}</view>
        </view>

        <view class="section">
          <view class="section-header">
            <text class="title">{{ $t('privateRecipe.detail.stepsTitle') }}</text>
          </view>
          <view v-if="recipe.cooking_steps?.length" class="step-list">
            <view class="step-item" v-for="step in recipe.cooking_steps" :key="step.step">
              <view class="step-number">
                <text>{{ step.step }}</text>
              </view>
              <view class="step-desc">
                <text>{{ step.description }}</text>
              </view>
            </view>
          </view>
          <view v-else class="empty-ingredients">{{ $t('privateRecipe.detail.emptySteps') }}</view>
        </view>

        <view class="bottom-actions">
          <button
            class="cook-btn"
            :class="{ 'cook-btn-disabled': cookBlocked }"
            :disabled="cookBlocked"
            :loading="cooking"
            @click="handleCookDone"
          >
            {{ cookBlocked ? $t('privateRecipe.detail.btnNotReady') : $t('privateRecipe.detail.btnCookDone') }}
          </button>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue';
import { onLoad, onShow } from '@dcloudio/uni-app';
import { useI18n } from 'vue-i18n';
import http from '../../utils/request';
import { getRecipeImage } from '../../utils/recipe-images';

const { t } = useI18n();

const id = ref('');
const loading = ref(true);
const recipe = ref(null);
const inventoryList = ref([]);
const cooking = ref(false);
const passedMatchRate = ref(0);
const addingToCart = ref({});

// const defaultImg = ... (Removed)

onLoad((options) => {
  id.value = options.id || '';
  if (options.match_rate) {
    passedMatchRate.value = parseFloat(options.match_rate);
  }
  if (id.value) {
    load();
    fetchInventory();
  }
});

const load = async () => {
  loading.value = true;
  try {
    recipe.value = await http.get(`/api/private-recipe/${id.value}`);
  } catch (e) {
    console.error(e);
  } finally {
    loading.value = false;
  }
};

const fetchInventory = async () => {
  try {
    const res = await http.get('/api/inventory', { params: { page: 1, page_size: 100 } });
    inventoryList.value = res.list || [];
  } catch (err) {
    console.error('Fetch inventory failed on private recipe detail', err);
  }
};

const inventoryRowsForIngredient = (ing) => {
  return inventoryList.value.filter(
    (item) => item.ingredient_name === ing.name && item.unit === ing.unit
  );
};

const inventoryTotalForIngredient = (ing) => {
  const rows = inventoryRowsForIngredient(ing);
  return rows.reduce((sum, r) => sum + Number(r.quantity || 0), 0);
};

const cookRequirementOk = (ing) => {
  const total = inventoryTotalForIngredient(ing);
  return total >= Number(ing.quantity);
};

const isIngredientShort = (ing) => {
  if (!ing || !recipe.value) return true;
  return !cookRequirementOk(ing);
};

const ingredientShortLabel = (ing) => {
  const total = inventoryTotalForIngredient(ing);
  if (!total) return t('privateRecipe.detail.statusMissing');
  return t('privateRecipe.detail.statusShort');
};

const getInventoryDisplay = (ing) => {
  const total = inventoryTotalForIngredient(ing);
  const rows = inventoryRowsForIngredient(ing);
  if (rows.length) {
    const q = Math.round(Number(total) * 100) / 100;
    return `${q}${ing.unit}`;
  }
  return t('privateRecipe.detail.noInventory');
};

const cookBlocked = computed(() => {
  if (!recipe.value?.ingredient_list?.length) return false;
  return recipe.value.ingredient_list.some((ing) => !cookRequirementOk(ing));
});

const handleCookDone = async () => {
  if (cookBlocked.value) {
    uni.showToast({
      title: t('privateRecipe.detail.errorNotReady'),
      icon: 'none'
    });
    return;
  }
  uni.showModal({
    title: t('privateRecipe.detail.modalCookTitle'),
    content: t('privateRecipe.detail.modalCookContent'),
    success: async (modalRes) => {
      if (!modalRes.confirm) return;
      try {
        cooking.value = true;
        await http.post('/api/history/add', {
          private_recipe_id: id.value
        });
        uni.showToast({ title: t('privateRecipe.detail.toastCookSaved'), icon: 'success' });
        setTimeout(() => {
          uni.navigateTo({ url: '/pages/history/index' });
        }, 1000);
      } catch (err) {
        console.error('Cook done failed', err);
      } finally {
        cooking.value = false;
      }
    }
  });
};

const addToShoppingList = async (ing, idx) => {
  if (addingToCart.value[idx]) return;
  addingToCart.value = { ...addingToCart.value, [idx]: true };
  try {
    await http.post('/api/shopping-list', {
      ingredient_name: ing.name,
      quantity: ing.quantity,
      unit: ing.unit
    });
    uni.showToast({ title: t('privateRecipe.detail.toastAddedToShoppingList'), icon: 'success' });
  } catch (err) {
    console.error('Add to shopping list failed', err);
  } finally {
    addingToCart.value = { ...addingToCart.value, [idx]: false };
  }
};

const goEdit = () => {
  uni.navigateTo({ url: `/pages/private-recipe/add?id=${id.value}` });
};

const remove = () => {
  uni.showModal({
    title: t('privateRecipe.detail.modalDeleteTitle'),
    content: t('privateRecipe.detail.modalDeleteContent'),
    success: async (res) => {
      if (!res.confirm) return;
      try {
        await http.delete(`/api/private-recipe/${id.value}`);
        uni.showToast({ title: t('privateRecipe.detail.toastDeleteSuccess'), icon: 'success' });
        setTimeout(() => uni.navigateBack(), 500);
      } catch (e) {
        console.error(e);
      }
    }
  });
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.privateRecipeDetail') });
});
</script>

<style lang="scss" scoped>
.recipe-detail-container {
  min-height: 100vh;
  background-color: #f8f9fa;
  padding-bottom: 90px;
}

.loading-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 80vh;
  color: $uni-text-color-grey;
  font-size: 14px;
}

.image-wrapper {
  position: relative;
  width: 100%;
  height: 220px;

  .main-image {
    width: 100%;
    height: 100%;
  }

  .private-banner {
    position: absolute;
    bottom: 12px;
    left: 16px;
    background: rgba(0, 0, 0, 0.55);
    padding: 4px 12px;
    border-radius: 14px;

    .private-banner-text {
      font-size: 12px;
      color: #fff;
      font-weight: bold;
    }
  }
}

.detail-card {
  margin-top: -24px;
  position: relative;
  background-color: #ffffff;
  border-top-left-radius: 24px;
  border-top-right-radius: 24px;
  padding: 24px 20px;
  min-height: 400px;
  box-shadow: 0 -8px 20px rgba(0, 0, 0, 0.02);

  .title-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 12px;

    .recipe-title {
      font-size: 22px;
      font-weight: bold;
      color: #2d3748;
      flex: 1;
      margin-right: 12px;
    }

    .match-badge {
      display: flex;
      flex-direction: column;
      align-items: center;
      background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
      padding: 4px 10px;
      border-radius: 12px;
      color: #fff;
      box-shadow: 0 4px 12px rgba(255, 107, 107, 0.25);

      .num {
        font-size: 14px;
        font-weight: bold;
      }
      .lbl {
        font-size: 9px;
        opacity: 0.9;
      }
    }
  }

  .meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 12px;

    .meta-tag {
      font-size: 11px;
      color: #666;
      background-color: #f7fafc;
      border: 1px solid #edf2f7;
      padding: 4px 10px;
      border-radius: 12px;
    }
  }

  .toolbar-row {
    display: flex;
    gap: 16px;
    margin-bottom: 16px;

    .tool-link {
      font-size: 14px;
      color: $uni-color-primary;
      font-weight: 600;
    }
    .danger {
      color: #cf1322;
    }
  }

  .notes-box {
    background: #fffbeb;
    border: 1px solid #ffe58f;
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 20px;

    .notes-label {
      font-size: 12px;
      color: #8c6d1f;
      font-weight: bold;
      display: block;
      margin-bottom: 6px;
    }
    .notes-body {
      font-size: 14px;
      color: #4a5568;
      line-height: 1.6;
    }
  }

  .section {
    margin-bottom: 28px;

    .section-header {
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      border-bottom: 2px solid #fff5f5;
      padding-bottom: 6px;
      margin-bottom: 14px;

      .title {
        font-size: 16px;
        font-weight: bold;
        color: #2d3748;
      }

      .sub {
        font-size: 12px;
        color: $uni-text-color-grey;
      }
    }

    .empty-ingredients {
      font-size: 13px;
      color: #a0aec0;
      padding: 12px 0;
    }

    .ingredient-list {
      background-color: #fafbfc;
      border-radius: 12px;
      padding: 8px 16px;

      .ingredient-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 12px 0;
        border-bottom: 1px dashed #edf2f7;

        &:last-child {
          border-bottom: none;
        }

        &.missing {
          .name {
            color: $uni-color-error;
            font-weight: bold;
          }
          .quantity {
            color: $uni-color-error;
          }
        }

        .left-info {
          display: flex;
          align-items: center;
          flex: 1;
          min-width: 0;

          .bullet {
            color: $uni-color-primary;
            margin-right: 8px;
            font-weight: bold;
          }

          .name-box {
            display: flex;
            flex-direction: column;
            min-width: 0;

            .name {
              font-size: 14px;
              color: #4a5568;
              font-weight: bold;
            }

            .inventory-indicator {
              font-size: 11px;
              color: #a0aec0;
              margin-top: 2px;

              &.have {
                color: $uni-color-success;
                font-weight: bold;
              }
            }
          }
        }

        .right-actions {
          display: flex;
          align-items: center;
          gap: 8px;
          flex-shrink: 0;
          margin-left: 12px;
        }

        .quantity {
          font-size: 14px;
          color: #718096;
        }

        .status-indicator {
          font-size: 10px;
          color: #ff3b30;
          background-color: #fff1f0;
          border: 1px solid #ffa39e;
          padding: 1px 5px;
          border-radius: 4px;
        }

        .add-to-cart-btn {
          height: 28px;
          padding: 0 12px;
          border-radius: 6px;
          background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 2px 6px rgba(255, 107, 107, 0.35);
          flex-shrink: 0;
          white-space: nowrap;

          &:active {
            transform: scale(0.96);
          }

          &.loading {
            background: #e2e8f0;
            box-shadow: none;
          }

          .add-to-cart-text {
            color: #fff;
            font-size: 12px;
            font-weight: bold;
            line-height: 1;
          }
        }
      }
    }

    .step-list {
      .step-item {
        display: flex;
        margin-bottom: 16px;

        .step-number {
          width: 24px;
          height: 24px;
          background-color: $uni-color-primary;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: #fff;
          font-size: 12px;
          font-weight: bold;
          margin-right: 12px;
          flex-shrink: 0;
        }

        .step-desc {
          flex: 1;
          font-size: 14px;
          color: #4a5568;
          line-height: 1.6;
        }
      }
    }
  }
}

.bottom-actions {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background-color: #fff;
  padding: 12px 20px;
  box-shadow: 0 -4px 15px rgba(0, 0, 0, 0.04);

  .cook-blocked-hint {
    margin-bottom: 10px;
    padding: 10px 12px;
    background-color: #fff7e6;
    border: 1px solid #ffd591;
    border-radius: 10px;
    font-size: 12px;
    color: #8c6d1f;
    line-height: 1.5;
  }

  .cook-btn {
    width: 100%;
    height: 48px;
    line-height: 48px;
    background: linear-gradient(135deg, #ff6b6b 0%, #ff8787 100%);
    color: #fff;
    font-size: 16px;
    font-weight: bold;
    border-radius: 24px;
    border: none;
    box-shadow: 0 6px 16px rgba(255, 107, 107, 0.35);

    &.cook-btn-disabled,
    &[disabled] {
      background: #e2e8f0;
      color: #718096;
      box-shadow: none;
    }
  }
}
</style>
