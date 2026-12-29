// Package existing stands for a models package generated earlier.
package existing

import (
	"context"

	"github.com/go-openapi/strfmt"
)

// Tag is hand-written.
type Tag struct {
	Name string `json:"name"`
}

// Post is hand-written.
type Post struct {
	Tag *Tag `json:"tag,omitempty"`
}

// Validate accepts anything.
func (*Post) Validate(strfmt.Registry) error { return nil }

// ContextValidate accepts anything.
func (*Post) ContextValidate(context.Context, strfmt.Registry) error { return nil }
