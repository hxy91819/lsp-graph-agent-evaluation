package main

import (
	"context"
	"fmt"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/api"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/service"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/store"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/worker"
)

func main() {
	repo := store.NewMemory()
	registry := worker.NewRegistry()
	registry.Register("email", func(_ context.Context, order domain.Order) error {
		fmt.Printf("email %s\n", order.ID)
		return nil
	})
	notifier := registryNotifier{registry: registry}
	svc := service.NewOrderService(repo, notifier)
	handler := api.NewHandler(svc)
	if err := handler.CreateOrder(context.Background(), "demo", 7); err != nil {
		panic(err)
	}
}

type registryNotifier struct{ registry *worker.Registry }

func (n registryNotifier) Notify(ctx context.Context, order domain.Order) error {
	return n.registry.Dispatch(ctx, "email", order)
}
