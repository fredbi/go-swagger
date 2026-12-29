// Package custom holds hand-written types for the external-types page.
package custom

import (
	"context"
	"errors"

	"github.com/go-openapi/strfmt"
)

// MyType validates itself.
type MyType struct {
	Name string `json:"name"`
}

// Validate rejects an empty name.
func (m MyType) Validate(strfmt.Registry) error {
	if m.Name == "" {
		return errors.New("custom: name is empty")
	}
	return nil
}

// ContextValidate does nothing.
func (m MyType) ContextValidate(context.Context, strfmt.Registry) error { return nil }

// OnlyValidate has Validate but no ContextValidate.
type OnlyValidate struct {
	Name string `json:"name"`
}

// Validate accepts anything.
func (m OnlyValidate) Validate(strfmt.Registry) error { return nil }

// Plain has no Validate method.
type Plain struct {
	Name string `json:"name"`
}

// MyString validates itself.
type MyString string

// Validate rejects an empty string.
func (s MyString) Validate(strfmt.Registry) error {
	if s == "" {
		return errors.New("custom: empty string")
	}
	return nil
}

// ContextValidate does nothing.
func (s MyString) ContextValidate(context.Context, strfmt.Registry) error { return nil }
