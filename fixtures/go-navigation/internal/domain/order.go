package domain

import "context"

// Order is deliberately small; the interesting relationships live across packages.
type Order struct {
	ID     string
	Amount int
}

// Repository is the semantic target for the definition/references tasks.
type Repository interface {
	Save(context.Context, *Order) error
	Find(context.Context, string) (Order, error)
}
