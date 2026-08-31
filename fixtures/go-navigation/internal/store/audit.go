package store

import (
	"context"
	"log"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
)

// AuditRepository adds a second semantic Save implementation and makes
// high-fan-out reference enumeration different from a word search.
type AuditRepository struct {
	inner domain.Repository
}

func NewAuditRepository(inner domain.Repository) *AuditRepository {
	return &AuditRepository{inner: inner}
}

func (r *AuditRepository) Save(ctx context.Context, order *domain.Order) error {
	log.Printf("saving order %s", order.ID)
	return r.inner.Save(ctx, order)
}

func (r *AuditRepository) Find(ctx context.Context, id string) (domain.Order, error) {
	return r.inner.Find(ctx, id)
}
