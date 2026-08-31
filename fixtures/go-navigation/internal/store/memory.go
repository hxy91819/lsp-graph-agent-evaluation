package store

import (
	"context"
	"fmt"
	"sync"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
)

// Memory implements domain.Repository. It intentionally has a high fan-out
// Save method: service, tests, and the audit path all exercise the same symbol.
type Memory struct {
	mu     sync.RWMutex
	orders map[string]domain.Order
}

func NewMemory() *Memory { return &Memory{orders: make(map[string]domain.Order)} }

func (m *Memory) Save(_ context.Context, order *domain.Order) error {
	if order == nil || order.ID == "" {
		return fmt.Errorf("order id is required")
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	m.orders[order.ID] = *order
	return nil
}

func (m *Memory) Find(_ context.Context, id string) (domain.Order, error) {
	m.mu.RLock()
	defer m.mu.RUnlock()
	order, ok := m.orders[id]
	if !ok {
		return domain.Order{}, fmt.Errorf("order %q not found", id)
	}
	return order, nil
}
