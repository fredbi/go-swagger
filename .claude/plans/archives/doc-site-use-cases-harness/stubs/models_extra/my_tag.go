package models

import (
	"context"

	"github.com/go-openapi/strfmt"
)

// MyTag is hand-written.
type MyTag struct {
	Name string `json:"name"`
}

// Validate accepts anything.
func (m MyTag) Validate(strfmt.Registry) error { return nil }

// ContextValidate accepts anything.
func (m MyTag) ContextValidate(context.Context, strfmt.Registry) error { return nil }
