package service

import (
	"context"
	"testing"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/store"
)

type recordingNotifier struct{ calls int }

func (n *recordingNotifier) Notify(_ context.Context, _ domain.Order) error {
	n.calls++
	return nil
}

func TestCreatePersistsAndNotifies(t *testing.T) {
	repo := store.NewMemory()
	notifier := &recordingNotifier{}
	svc := NewOrderService(repo, notifier)
	order := domain.Order{ID: "o-1", Amount: 42}
	if err := svc.Create(context.Background(), order); err != nil {
		t.Fatal(err)
	}
	got, err := repo.Find(context.Background(), order.ID)
	if err != nil {
		t.Fatal(err)
	}
	if got != order {
		t.Fatalf("stored order = %#v, want %#v", got, order)
	}
	if notifier.calls != 1 {
		t.Fatalf("notify calls = %d, want 1", notifier.calls)
	}
}
