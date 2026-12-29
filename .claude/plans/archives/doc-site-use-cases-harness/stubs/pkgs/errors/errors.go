// Package errors clashes with github.com/go-openapi/errors on purpose.
package errors

import (
	"context"

	"github.com/go-openapi/strfmt"
)

// Code is an error code.
type Code struct {
	Value int `json:"value"`
}

// Validate accepts anything.
func (Code) Validate(strfmt.Registry) error { return nil }

// ContextValidate accepts anything.
func (Code) ContextValidate(context.Context, strfmt.Registry) error { return nil }
