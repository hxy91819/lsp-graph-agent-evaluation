package service

import (
	"context"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
)

// CreateBatch is intentionally small but adds another caller of Save.
func (s *OrderService) CreateBatch(ctx context.Context, orders []domain.Order) error {
	for i := range orders {
		if err := s.repo.Save(ctx, &orders[i]); err != nil {
			return err
		}
	}
	return nil
}
