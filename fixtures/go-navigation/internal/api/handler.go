package api

import (
	"context"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/service"
)

type Handler struct{ service *service.OrderService }

func NewHandler(svc *service.OrderService) *Handler { return &Handler{service: svc} }

func (h *Handler) CreateOrder(ctx context.Context, id string, amount int) error {
	return h.service.Create(ctx, domain.Order{ID: id, Amount: amount})
}
