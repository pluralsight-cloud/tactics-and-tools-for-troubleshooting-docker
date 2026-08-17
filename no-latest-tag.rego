# METADATA
# title: No unpinned "latest" tag
# description: Flags images built from a base image tagged `:latest` instead of a pinned version. Unpinned tags make builds non-reproducible, since `:latest` can point to a different image tomorrow.
# custom:
#   name: no-latest-tag
#   result_type: generic
#   weight: 5
#   not_compliant_title: Base image uses the "latest" tag
#   details_order:
#   - image
#   - reason
package docker.scout

import rego.v1

# A policy always needs a boolean `pass` rule and a `violation` set.
# The standard shape: pass only when there are zero violations.
default pass := false

pass if {
	count(violation) == 0
}

# Flag any image whose reference ends in ":latest"
violation contains v if {
	image := input.source.image.name
	endswith(image, ":latest")
	v := {
		"message": sprintf("Image %s is pinned to the 'latest' tag instead of a fixed version", [image]),
		"detail": {
			"image": image,
			"reason": "unpinned 'latest' tag reduces build reproducibility",
		},
	}
}
