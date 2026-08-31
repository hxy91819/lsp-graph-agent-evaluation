package store

import (
	"context"
	"testing"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
)

func TestMemorySaveCanBeCalledThroughConcreteType(t *testing.T) {
	repo := NewMemory()
	order := &domain.Order{ID: "direct-1", Amount: 3}
	if err := repo.Save(context.Background(), order); err != nil {
		t.Fatal(err)
	}
	if _, err := repo.Find(context.Background(), order.ID); err != nil {
		t.Fatal(err)
	}
}
