// This reference test is intentionally kept outside the Go module. In a blind
// run, copy it into fixtures/go-navigation/internal/service from a private
// mount after the Agent exits, then run `go test ./...`.
package service

import (
	"context"
	"errors"
	"testing"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/store"
)

type hiddenFailingNotifier struct {
	repo              domain.Repository
	err               error
	persistedAtNotify bool
}

func (n *hiddenFailingNotifier) Notify(ctx context.Context, order domain.Order) error {
	_, findErr := n.repo.Find(ctx, order.ID)
	n.persistedAtNotify = findErr == nil
	return n.err
}

func TestCreatePersistsBeforeNotifyAndWrapsError(t *testing.T) {
	wantErr := errors.New("notification unavailable")
	repo := store.NewMemory()
	notifier := &hiddenFailingNotifier{repo: repo, err: wantErr}
	svc := NewOrderService(repo, notifier)
	order := domain.Order{ID: "hidden-1", Amount: 9}

	err := svc.Create(context.Background(), order)
	if !errors.Is(err, wantErr) {
		t.Fatalf("Create error = %v, want errors.Is(..., wantErr)", err)
	}
	if !notifier.persistedAtNotify {
		t.Fatal("order was not persisted when Notify was called")
	}
	if got, findErr := repo.Find(context.Background(), order.ID); findErr != nil || got != order {
		t.Fatalf("persisted order = %#v, find error = %v; want %#v", got, findErr, order)
	}
}
