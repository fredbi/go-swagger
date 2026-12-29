package custom

import (
	"context"

	"github.com/go-openapi/errors"
	"github.com/go-openapi/strfmt"
)

type Book struct {
	Author string  `json:"author"`
	Price  float64 `json:"price"`
}

func (b Book) Validate(_ strfmt.Registry) error {
	if b.Author == "Some author" && b.Price > 1000 {
		return errors.New(422, "price: too expensive for %s", b.Author)
	}
	return nil
}

func (b Book) ContextValidate(_ context.Context, _ strfmt.Registry) error { return nil }
