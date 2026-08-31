package worker

import (
	"context"
	"fmt"

	"github.com/hxy91819/lsp-graph-agent-evaluation/fixtures/go-navigation/internal/domain"
)

type Handler func(context.Context, domain.Order) error

// Registry models a runtime string dispatch edge. A static references query
// can see Handler, but it cannot infer every string-to-handler relationship.
type Registry struct{ handlers map[string]Handler }

func NewRegistry() *Registry { return &Registry{handlers: make(map[string]Handler)} }

func (r *Registry) Register(name string, handler Handler) { r.handlers[name] = handler }

func (r *Registry) Dispatch(ctx context.Context, name string, order domain.Order) error {
	handler, ok := r.handlers[name]
	if !ok {
		return fmt.Errorf("unknown handler %q", name)
	}
	return handler(ctx, order)
}
