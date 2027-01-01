import type { components } from "./api.generated";
import { apiRequest } from "./auth";

export type PublicListing = components["schemas"]["PublicListing"];
export type ListingPage = components["schemas"]["ListingPage"];
export type BuyerConstraints = components["schemas"]["BuyerConstraints"];
export type Fulfillment = components["schemas"]["Fulfillment"];

export const buyerApi = {
  listings: (q: string, category: string, offset: number, signal?: AbortSignal) => {
    const params = new URLSearchParams({ q, category, offset: String(offset), limit: "24" });
    return apiRequest<ListingPage>("/listings?" + params.toString(), { signal });
  },
  listing: (id: string, signal?: AbortSignal) =>
    apiRequest<PublicListing>("/listings/" + encodeURIComponent(id), { signal }),
  preferences: (signal?: AbortSignal) =>
    apiRequest<BuyerConstraints | null>("/me/buyer-constraints", { signal }),
  save: (data: BuyerConstraints) =>
    apiRequest<BuyerConstraints>("/me/buyer-constraints", {
      method: "PUT", body: JSON.stringify(data),
    }),
};
