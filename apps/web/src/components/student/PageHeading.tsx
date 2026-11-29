import type { ComponentProps } from "react";
import { PageHeader } from "../../ui";

/** The heading of every student page: exactly one h1 per page, same look everywhere. */
export function PageHeading(props: ComponentProps<typeof PageHeader>) {
  return <PageHeader {...props} />;
}
