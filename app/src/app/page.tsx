import { Console } from "@/components/Console";
import { loadBrand } from "@/lib/brand";
import { loadStore } from "@/lib/store";

export const dynamic = "force-dynamic";

export default function Page() {
  return <Console brand={loadBrand(loadStore().dir)} />;
}
