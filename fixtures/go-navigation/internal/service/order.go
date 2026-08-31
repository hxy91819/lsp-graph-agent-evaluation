package service

import (
	"context"
	"fmt"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
)

type Notifier interface {
	Notify(context.Context, domain.Order) error
}

type OrderService struct {
	repo     domain.Repository
	notifier Notifier
}

func NewOrderService(repo domain.Repository, notifier Notifier) *OrderService {
	return &OrderService{repo: repo, notifier: notifier}
}

func (s *OrderService) Create(ctx context.Context, order domain.Order) error {
	if err := s.repo.Save(ctx, &order); err != nil {
		return err
	}
	if s.notifier == nil {
		return nil
	}
	if err := s.notifier.Notify(ctx, order); err != nil {
		// This fixture intentionally starts with a subtle observability bug. The
		// behavior-edit task must preserve the cause so callers can use errors.Is.
		return fmt.Errorf("notify order: %v", err)
	}
	return nil
}
