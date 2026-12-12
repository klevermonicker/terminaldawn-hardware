# Build report

| part | qty | printer | material | print size (mm) | orientation |
|---|---|---|---|---|---|
| test_pad_coupon | 1 | Snapmaker U1 | PETG | 62.0 x 78.2 x 16.1 | bottom down; no supports |
| pad_bezel_body | 1 | Snapmaker U1 | PETG dark (multi-material with diffuser) | 46.1 x 46.1 x 4.5 | top face down; channel keys up |
| pad_bezel_diffuser | 1 | Snapmaker U1 | PETG translucent (same job as body) | 43.0 x 43.0 x 2.4 | same orientation as body |
| button_cap | 2 | Snapmaker U1 | PETG or TPU 95A | 18.2 x 18.2 x 6.0 | roof down; no supports |

## Fit checks

```
PASS envelope test_pad_coupon: 62.0 x 78.2 x 16.1 (limit 255.0)
PASS envelope pad_bezel_body: 46.0 x 46.0 x 4.4 (limit 255.0)
PASS envelope pad_bezel_diffuser: 43.0 x 43.0 x 2.4 (limit 255.0)
PASS envelope button_cap: 18.2 x 18.2 x 6.0 (limit 255.0)
PASS clearance pad module vs test_pad_coupon: overlap 0.00 mm^3
PASS clearance MX buttons vs test_pad_coupon: overlap 0.00 mm^3
PASS clearance pad module vs pad_bezel_body: overlap 0.00 mm^3
PASS clearance pad module vs pad_bezel_diffuser: overlap 0.00 mm^3
PASS clearance pad_bezel_body vs test_pad_coupon: overlap 0.00 mm^3
PASS clearance button_cap vs test_pad_coupon: overlap 0.00 mm^3
PASS clearance button_cap pressed vs test_pad_coupon: overlap 0.00 mm^3
PASS bezel OD edge -> keyboard pocket (surface land at the thumb tip): 1.40 mm (pad centre -> PCB edge 25.00)
PASS LED channel -> keyboard pocket wall: 2.90 mm
PASS LED channel -> pad seat wall: 1.25 mm
PASS bezel inner lip 2.50 mm, outer rim 1.50 mm
```
