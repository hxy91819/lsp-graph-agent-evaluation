package worker

import (
	"context"
	"testing"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
)

func TestRegistryDispatchesRegisteredHandler(t *testing.T) {
	registry := NewRegistry()
	called := false
	registry.Register("email", func(_ context.Context, got domain.Order) error {
		called = got.ID == "o-2"
		return nil
	})
	if err := registry.Dispatch(context.Background(), "email", domain.Order{ID: "o-2"}); err != nil {
		t.Fatal(err)
	}
	if !called {
		t.Fatal("registered handler was not called")
	}
}
