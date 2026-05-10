<template>
  <view class="recipe-detail-container">
    <view v-if="loading" class="loading-state">
      <text>{{ $t('recipe.detail.loading') }}</text>
    </view>

    <view v-else-if="recipe" class="content">
      <!-- Main visual -->
      <view class="image-wrapper">
        <image 
          class="main-image" 
          :src="getRecipeImage(recipe.recipe_name, recipe.image_url)" 
          mode="aspectFill"
        ></image>
        <view class="favorite-action" @click="toggleFavorite">
          <text class="fav-icon" :class="{ active: recipe.is_favorite }">
            {{ recipe.is_favorite ? '❤️' : '🤍' }}
          </text>
        </view>
      </view>

      <!-- Content details -->
      <view class="detail-card">
        <view class="title-row">
          <text class="recipe-title">{{ recipe.recipe_name }}</text>
          <view class="match-badge" v-if="recipe.match_rate !== undefined || passedMatchRate > 0">
            <text class="num">{{ ((passedMatchRate || recipe.match_rate) * 100).toFixed(0) }}%</text>
            <text class="lbl">{{ $t('recipe.detail.matchLabel') }}</text>
          </view>
        </view>

        <!-- Match rate progress bar -->
        <view class="match-progress-section" v-if="recipe.match_rate !== undefined || passedMatchRate > 0">
          <view class="progress-bar">
            <view class="progress-fill" :style="{ width: `${((passedMatchRate || recipe.match_rate) * 100).toFixed(1)}%` }"></view>
          </view>
          <view class="progress-labels">
            <view class="label-group">
              <text class="label-dot have">●</text>
              <text class="label-text">{{ $t('recipe.detail.have', { count: getHaveIngredientsCount() }) }}</text>
            </view>
            <view class="label-group">
              <text class="label-dot missing">●</text>
              <text class="label-text">{{ $t('recipe.detail.missing', { count: getMissingIngredientsCount() }) }}</text>
            </view>
          </view>
        </view>

        <!-- Meta tags -->
        <view class="meta-row">
          <text class="meta-tag">⏱ {{ recipe.cooking_time }}{{ $t('recipe.detail.minUnit') }}</text>
          <text class="meta-tag">🔥 {{ recipe.difficulty_level }}</text>
          <text class="meta-tag">🍜 {{ recipe.cuisine_type }}</text>
          <text class="meta-tag">👅 {{ recipe.flavor_type }}</text>
        </view>

        <!-- Ingredients required -->
        <view class="section">
          <view class="section-header">
            <text class="title">{{ $t('recipe.detail.ingredientsTitle') }}</text>
            <text class="sub">{{ $t('recipe.detail.ingredientsCount', { count: recipe.ingredient_list.length }) }}</text>
          </view>
          <view class="ingredient-list">
            <view
              class="ingredient-item"
              v-for="(ing, idx) in recipe.ingredient_list"
              :key="idx"
              :class="{ 'missing': isIngredientShort(ing) }"
            >
              <view class="left-info">
                <text class="bullet">•</text>
                <view class="name-box">
                  <text class="name">{{ ing.name }}</text>
                  <!-- Beautiful inventory visual indicator -->
                  <text class="inventory-indicator" :class="{ 'have': !isIngredientShort(ing) }">
                    {{ $t('recipe.detail.currentInventory', { inventory: getInventoryDisplay(ing) }) }}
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
                  <text class="add-to-cart-text">{{ addingToCart[idx] ? '…' : $t('recipe.detail.btnAddToShoppingList') }}</text>
                </view>
              </view>
            </view>
          </view>
        </view>

        <!-- Cooking steps -->
        <view class="section">
          <view class="section-header">
            <text class="title">{{ $t('recipe.detail.stepsTitle') }}</text>
          </view>
          <view class="step-list">
            <view class="step-item" v-for="step in recipe.cooking_steps" :key="step.step">
              <view class="step-number">
                <text>{{ step.step }}</text>
              </view>
              <view class="step-desc">
                <text>{{ step.description }}</text>
              </view>
            </view>
          </view>
        </view>

        <!-- Fixed bottom actions -->
        <view class="bottom-actions">
          <button
            class="cook-btn"
            :class="{ 'cook-btn-disabled': cookBlocked }"
            :disabled="cookBlocked"
            :loading="cooking"
            @click="handleCookDone"
          >
            {{ cookBlocked ? $t('recipe.detail.btnNotReady') : $t('recipe.detail.btnCookDone') }}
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

const recipeId = ref('');
const loading = ref(true);
const recipe = ref(null);
const inventoryList = ref([]);
const cooking = ref(false);

// const defaultImg = ... (Removed)

const passedMatchRate = ref(0);
const addingToCart = ref({});

onLoad((options) => {
  recipeId.value = options.id;
  if (options.match_rate) {
    passedMatchRate.value = parseFloat(options.match_rate);
  }
  fetchRecipe();
  fetchInventory();
});

const fetchRecipe = async () => {
  try {
    loading.value = true;
    const res = await http.get(`/api/recipe/${recipeId.value}`);
    recipe.value = res;
  } catch (err) {
    console.error('Fetch recipe details failed', err);
  } finally {
    loading.value = false;
  }
};

const fetchInventory = async () => {
  try {
    const res = await http.get('/api/inventory', { params: { page: 1, page_size: 100 } });
    inventoryList.value = res.list || [];
  } catch (err) {
    console.error('Fetch inventory failed on recipe detail', err);
  }
};

const goBack = () => {
  uni.navigateBack();
};

/** 与后端 history/add 一致：按「食材名 + 单位」匹配库存；同名同单位多条会合计 */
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
  if (recipe.value.missing_ingredients?.length) {
    if (recipe.value.missing_ingredients.some((m) => m.name === ing.name)) return true;
  }
  return !cookRequirementOk(ing);
};

const getHaveIngredientsCount = () => {
  if (!recipe.value?.ingredient_list?.length) return 0;
  return recipe.value.ingredient_list.filter((ing) => !isIngredientShort(ing)).length;
};

const getMissingIngredientsCount = () => {
  if (!recipe.value?.ingredient_list?.length) return 0;
  return recipe.value.ingredient_list.filter((ing) => isIngredientShort(ing)).length;
};

const ingredientShortLabel = (ing) => {
  const total = inventoryTotalForIngredient(ing);
  if (!total) return t('recipe.detail.statusMissing');
  return t('recipe.detail.statusShort');
};

const getInventoryDisplay = (ing) => {
  const total = inventoryTotalForIngredient(ing);
  const rows = inventoryRowsForIngredient(ing);
  if (rows.length) {
    const q = Math.round(Number(total) * 100) / 100;
    return `${q}${ing.unit}`;
  }
  return t('recipe.detail.noInventory');
};

const cookBlocked = computed(() => {
  if (!recipe.value?.ingredient_list?.length) return false;
  return recipe.value.ingredient_list.some((ing) => !cookRequirementOk(ing));
});

const toggleFavorite = async () => {
  try {
    if (recipe.value.is_favorite) {
      await http.delete(`/api/favorite/remove/${recipeId.value}`);
      recipe.value.is_favorite = false;
      uni.showToast({ title: t('recipe.detail.toastUnfavorite'), icon: 'none' });
    } else {
      await http.post('/api/favorite/add', { recipe_id: recipeId.value });
      recipe.value.is_favorite = true;
      uni.showToast({ title: t('recipe.detail.toastFavorite'), icon: 'success' });
    }
  } catch (err) {
    console.error('Favorite toggle failed', err);
  }
};

const handleCookDone = async () => {
  if (cookBlocked.value) {
    uni.showToast({
      title: t('recipe.detail.errorNotReady'),
      icon: 'none'
    });
    return;
  }
  uni.showModal({
    title: t('recipe.detail.modalCookTitle'),
    content: t('recipe.detail.modalCookContent'),
    success: async (modalRes) => {
      if (modalRes.confirm) {
        try {
          cooking.value = true;
          await http.post('/api/history/add', {
            recipe_id: recipeId.value
          });

          uni.showToast({ title: t('recipe.detail.toastCookSaved'), icon: 'success' });

          setTimeout(() => {
            uni.navigateTo({ url: '/pages/history/index' });
          }, 1000);
        } catch (err) {
          console.error('Cook done failed', err);
        } finally {
          cooking.value = false;
        }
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
      unit: ing.unit,
      source_recipe_id: recipeId.value
    });
    uni.showToast({ title: t('recipe.detail.toastAddedToShoppingList'), icon: 'success' });
  } catch (err) {
    console.error('Add to shopping list failed', err);
  } finally {
    addingToCart.value = { ...addingToCart.value, [idx]: false };
  }
};

onShow(() => {
  uni.setNavigationBarTitle({ title: t('nav.recipeDetail') });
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
  height: 280px;

  .main-image {
    width: 100%;
    height: 100%;
  }

  .back-btn {
    position: absolute;
    top: 40px;
    left: 20px;
    width: 40px;
    height: 40px;
    border-radius: 20px;
    background-color: rgba(255,255,255,0.7);
    display: flex;
    align-items: center;
    justify-content: center;

    .arrow {
      font-size: 20px;
      color: #333;
      font-weight: bold;
    }
  }

  .favorite-action {
    position: absolute;
    top: 40px;
    right: 20px;
    width: 40px;
    height: 40px;
    border-radius: 20px;
    background-color: rgba(255,255,255,0.7);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 4px 10px rgba(0,0,0,0.1);

    .fav-icon {
      font-size: 20px;
      
      &.active {
        transform: scale(1.1);
      }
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
  box-shadow: 0 -8px 20px rgba(0,0,0,0.02);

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
    flex-wrap: nowrap;
    gap: 8px;
    margin-bottom: 24px;

    .meta-tag {
      font-size: 11px;
      color: #666;
      background-color: #f7fafc;
      border: 1px solid #edf2f7;
      padding: 4px 10px;
      border-radius: 12px;
    }
  }

  .match-progress-section {
    margin-bottom: 24px;
    padding: 12px 0;
    border-bottom: 1px solid #edf2f7;

    .progress-bar {
      width: 100%;
      height: 6px;
      background-color: #edf2f7;
      border-radius: 3px;
      overflow: hidden;
      margin-bottom: 10px;

      .progress-fill {
        height: 100%;
        background: linear-gradient(90deg, $uni-color-success 0%, #52c41a 100%);
        border-radius: 3px;
        transition: width 0.4s ease-in-out;
      }
    }

    .progress-labels {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .label-group {
        display: flex;
        align-items: center;
        gap: 6px;

        .label-dot {
          font-size: 10px;

          &.have {
            color: $uni-color-success;
          }

          &.missing {
            color: $uni-color-error;
          }
        }

        .label-text {
          font-size: 11px;
          color: #718096;
          font-weight: 500;
        }
      }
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

          .bullet {
            color: $uni-color-primary;
            margin-right: 8px;
            font-weight: bold;
          }

          .name-box {
            display: flex;
            flex-direction: column;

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
          margin-left: 8px;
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
          transition: transform 0.15s ease;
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
  box-shadow: 0 -4px 15px rgba(0,0,0,0.04);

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

    &:active {
      transform: scale(0.98);
    }

    &.cook-btn-disabled,
    &[disabled] {
      background: #e2e8f0;
      color: #718096;
      box-shadow: none;
      opacity: 1;
    }

    &.cook-btn-disabled:active,
    &[disabled]:active {
      transform: none;
    }
  }
}
</style>
