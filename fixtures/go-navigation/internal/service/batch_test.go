package service

import (
	"context"
	"testing"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/store"
)

func TestCreateBatchPersistsEveryOrder(t *testing.T) {
	repo := store.NewMemory()
	svc := NewOrderService(repo, nil)
	orders := []domain.Order{{ID: "b-1"}, {ID: "b-2"}}
	if err := svc.CreateBatch(context.Background(), orders); err != nil {
		t.Fatal(err)
	}
	for _, order := range orders {
		if _, err := repo.Find(context.Background(), order.ID); err != nil {
			t.Fatalf("order %s was not persisted: %v", order.ID, err)
		}
	}
}
