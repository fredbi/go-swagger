// Package custom has the same name as example.com/doc/custom on purpose.
package custom

import (
	"context"

	"github.com/go-openapi/strfmt"
)

// Other is hand-written.
type Other struct {
	Name string `json:"name"`
}

// Validate accepts anything.
func (Other) Validate(strfmt.Registry) error { return nil }

// ContextValidate accepts anything.
func (Other) ContextValidate(context.Context, strfmt.Registry) error { return nil }
