<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <!-- Budget Slider -->
    <div class="card budget-card">
      <div class="budget-slider-row">
        <label class="budget-label">{{ t('restocking.budgetSlider') }}</label>
        <span class="budget-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</span>
      </div>
      <input
        type="range"
        class="budget-range"
        min="10000"
        max="500000"
        step="5000"
        v-model.number="budget"
      />
      <div class="budget-range-limits">
        <span>{{ currencySymbol }}10,000</span>
        <span>{{ currencySymbol }}500,000</span>
      </div>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>

      <!-- Success Banner -->
      <div v-if="showSuccess" class="success-banner">
        {{ t('restocking.orderSuccess') }}
      </div>

      <!-- Summary Cards -->
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.currentBudget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ totalCost.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</div>
        </div>
        <div :class="['stat-card', remainingBudget < 0 ? 'danger' : 'success']">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ remainingBudget.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</div>
        </div>
      </div>

      <!-- Recommendations Table -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.title') }}</h3>
          <button
            class="place-order-btn"
            :disabled="totalCost === 0 || remainingBudget < 0"
            @click="handlePlaceOrder"
          >
            {{ t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendations.length === 0" class="no-data">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table class="recommendations-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.warehouse') }}</th>
                <th class="col-num">{{ t('restocking.table.currentStock') }}</th>
                <th class="col-num">{{ t('restocking.table.forecastedDemand') }}</th>
                <th class="col-num">{{ t('restocking.table.deficit') }}</th>
                <th class="col-num">{{ t('restocking.table.needScore') }}</th>
                <th class="col-num">{{ t('restocking.table.unitCost') }}</th>
                <th class="col-qty">{{ t('restocking.table.quantity') }}</th>
                <th class="col-num">{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.sku">
                <td><code class="sku-code">{{ rec.sku }}</code></td>
                <td>{{ translateProductName(rec.item_name) }}</td>
                <td>{{ rec.warehouse }}</td>
                <td class="col-num">{{ rec.current_stock.toLocaleString() }}</td>
                <td class="col-num">{{ rec.forecasted_demand.toLocaleString() }}</td>
                <td class="col-num deficit">{{ rec.deficit.toLocaleString() }}</td>
                <td class="col-num">{{ rec.need_score.toFixed(2) }}</td>
                <td class="col-num">{{ currencySymbol }}{{ rec.unit_cost.toFixed(2) }}</td>
                <td class="col-qty">
                  <input
                    type="number"
                    class="qty-input"
                    min="0"
                    :value="rec.recommended_qty"
                    @input="handleQtyChange(rec, $event)"
                  />
                </td>
                <td class="col-num">{{ currencySymbol }}{{ rec.line_total.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</td>
                <td>
                  <span :class="['badge', rec.trend]">
                    {{ t(`trends.${rec.trend}`) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Submitted Orders -->
      <div v-if="submittedOrders.length > 0" class="card submitted-orders-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.submittedOrders.title') }}</h3>
        </div>
        <div class="table-container">
          <table class="submitted-orders-table">
            <thead>
              <tr>
                <th>{{ t('restocking.submittedOrders.orderNumber') }}</th>
                <th>{{ t('restocking.submittedOrders.submittedDate') }}</th>
                <th class="col-num">{{ t('restocking.submittedOrders.itemsCount') }}</th>
                <th class="col-num">{{ t('restocking.submittedOrders.totalCost') }}</th>
                <th>{{ t('restocking.submittedOrders.expectedDelivery') }}</th>
                <th>{{ t('restocking.submittedOrders.leadTime') }}</th>
                <th>{{ t('restocking.submittedOrders.status') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="order in submittedOrders" :key="order.order_number">
                <td><strong>{{ order.order_number }}</strong></td>
                <td>{{ formatDate(order.submitted_date) }}</td>
                <td class="col-num">{{ order.items.length }}</td>
                <td class="col-num">{{ currencySymbol }}{{ order.total_cost.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</td>
                <td>{{ formatDate(order.expected_delivery) }}</td>
                <td>
                  <span class="badge info">
                    {{ order.lead_time_days }} {{ t('restocking.submittedOrders.days') }}
                  </span>
                </td>
                <td>
                  <span class="badge info">{{ t('status.submitted') }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div v-else class="no-submitted-orders">
        {{ t('restocking.submittedOrders.noOrders') }}
      </div>

    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()
    const { getCurrentFilters } = useFilters()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const budget = ref(50000)
    const loading = ref(false)
    const error = ref(null)
    const recommendations = ref([])
    const submittedOrders = ref([])
    const showSuccess = ref(false)

    // Derived totals — recalculated locally whenever recommendations change
    const totalCost = computed(() => {
      return recommendations.value.reduce((sum, rec) => sum + rec.line_total, 0)
    })

    const remainingBudget = computed(() => {
      return budget.value - totalCost.value
    })

    const loadRecommendations = async () => {
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        // Store recommended_qty and line_total as mutable fields on each item
        recommendations.value = data.recommendations.map(rec => ({
          ...rec,
          recommended_qty: rec.recommended_qty,
          line_total: rec.line_total
        }))
      } catch (err) {
        error.value = 'Failed to load recommendations: ' + err.message
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    const loadSubmittedOrders = async () => {
      try {
        submittedOrders.value = await api.getRestockingOrders()
      } catch (err) {
        // Non-critical — log and continue
        console.error('Failed to load submitted orders:', err)
      }
    }

    // When the user edits a quantity cell, update line_total locally and recompute totals
    const handleQtyChange = (rec, event) => {
      const qty = parseInt(event.target.value, 10) || 0
      // Find the matching item in recommendations by sku and update it reactively
      const idx = recommendations.value.findIndex(r => r.sku === rec.sku)
      if (idx !== -1) {
        const updated = { ...recommendations.value[idx], recommended_qty: qty, line_total: qty * recommendations.value[idx].unit_cost }
        recommendations.value.splice(idx, 1, updated)
      }
    }

    // Recalculate all line totals (utility, kept for reference)
    const recalculate = () => {
      recommendations.value = recommendations.value.map(rec => ({
        ...rec,
        line_total: rec.recommended_qty * rec.unit_cost
      }))
    }

    const handlePlaceOrder = async () => {
      const itemsToOrder = recommendations.value.filter(rec => rec.recommended_qty > 0)
      if (itemsToOrder.length === 0) return

      const confirmed = window.confirm(t('restocking.confirmMessage'))
      if (!confirmed) return

      try {
        await api.submitRestockingOrder({
          items: itemsToOrder.map(rec => ({
            sku: rec.sku,
            item_name: rec.item_name,
            quantity: rec.recommended_qty,
            unit_cost: rec.unit_cost,
            line_total: rec.line_total,
            warehouse: rec.warehouse
          })),
          total_cost: totalCost.value
        })

        showSuccess.value = true
        setTimeout(() => {
          showSuccess.value = false
        }, 3000)

        // Refresh submitted orders list
        await loadSubmittedOrders()
      } catch (err) {
        error.value = 'Failed to submit order: ' + err.message
        console.error(err)
      }
    }

    const formatDate = (dateString) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return dateString
      return date.toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    // Debounced watch on budget — re-fetch recommendations 300ms after slider stops
    let debounceTimer = null
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => {
        loadRecommendations()
      }, 300)
    })

    onMounted(() => {
      loadRecommendations()
      loadSubmittedOrders()
    })

    return {
      t,
      currencySymbol,
      translateProductName,
      budget,
      loading,
      error,
      recommendations,
      submittedOrders,
      showSuccess,
      totalCost,
      remainingBudget,
      handleQtyChange,
      recalculate,
      handlePlaceOrder,
      formatDate
    }
  }
}
</script>

<style scoped>
.restocking {
  padding-bottom: 2rem;
}

/* Budget Slider Card */
.budget-card {
  margin-bottom: 1.5rem;
  padding: 1.5rem;
}

.budget-slider-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #475569;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #2563eb;
  letter-spacing: -0.025em;
}

.budget-range {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 6px;
  background: #e2e8f0;
  border-radius: 3px;
  outline: none;
  cursor: pointer;
  transition: background 0.2s;
}

.budget-range::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #2563eb;
  cursor: pointer;
  border: 2px solid #ffffff;
  box-shadow: 0 1px 4px rgba(37, 99, 235, 0.4);
  transition: box-shadow 0.2s;
}

.budget-range::-webkit-slider-thumb:hover {
  box-shadow: 0 1px 8px rgba(37, 99, 235, 0.6);
}

.budget-range::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #2563eb;
  cursor: pointer;
  border: 2px solid #ffffff;
  box-shadow: 0 1px 4px rgba(37, 99, 235, 0.4);
}

.budget-range-limits {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: #94a3b8;
}

/* Success Banner */
.success-banner {
  background: #d1fae5;
  color: #065f46;
  padding: 0.875rem 1.25rem;
  border-radius: 8px;
  margin-bottom: 1.25rem;
  font-size: 0.938rem;
  font-weight: 500;
  border: 1px solid #a7f3d0;
}

/* Place Order Button */
.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
  opacity: 0.7;
}

/* Recommendations Table */
.recommendations-table {
  width: 100%;
  table-layout: auto;
}

.col-num {
  text-align: right;
}

.col-qty {
  text-align: center;
  width: 100px;
}

.sku-code {
  font-family: 'Courier New', Courier, monospace;
  font-size: 0.8rem;
  background: #f1f5f9;
  padding: 0.125rem 0.375rem;
  border-radius: 4px;
  color: #475569;
}

.deficit {
  color: #dc2626;
  font-weight: 600;
}

.qty-input {
  width: 80px;
  padding: 0.25rem 0.375rem;
  border: 1px solid #e2e8f0;
  border-radius: 4px;
  font-size: 0.875rem;
  text-align: right;
  color: #334155;
  background: #f8fafc;
  transition: border-color 0.15s;
}

.qty-input:focus {
  outline: none;
  border-color: #2563eb;
  background: #ffffff;
}

/* No data state */
.no-data {
  text-align: center;
  padding: 3rem;
  color: #94a3b8;
  font-size: 0.938rem;
}

/* Submitted Orders Card — blue left-border accent */
.submitted-orders-card {
  border-left: 4px solid #2563eb;
}

.submitted-orders-table {
  width: 100%;
}

/* No submitted orders notice */
.no-submitted-orders {
  text-align: center;
  color: #94a3b8;
  font-size: 0.875rem;
  padding: 1rem 0;
}
</style>
