import { apiRequest } from "./auth";
import type { components } from "./api.generated";

export type OwnedListing = components["schemas"]["OwnedListing"];
export type ListingCreate = components["schemas"]["ListingCreate"];
export type ListingUpdate = components["schemas"]["ListingUpdate"];
export type SellerConstraints = components["schemas"]["SellerConstraints"];
export type Category = components["schemas"]["ListingCategory"];
export type Condition = components["schemas"]["ListingCondition"];

export const sellerApi = {
  mine: (signal?: AbortSignal) => apiRequest<OwnedListing[]>("/me/listings", { signal }),
  get: (id: string, signal?: AbortSignal) => apiRequest<OwnedListing>("/me/listings/" + id, { signal }),
  create: (data: ListingCreate) => apiRequest<OwnedListing>("/listings", {
    method: "POST", body: JSON.stringify(data),
  }),
  update: (id: string, data: ListingUpdate) => apiRequest<OwnedListing>("/listings/" + id, {
    method: "PATCH", body: JSON.stringify(data),
  }),
  remove: (id: string) => apiRequest<void>("/listings/" + id, { method: "DELETE" }),
  upload: (id: string, file: File) => {
    const body = new FormData();
    body.append("file", file);
    return apiRequest<OwnedListing>("/listings/" + id + "/images", { method: "POST", body });
  },
  removeImage: (id: string, imageId: string) => apiRequest<OwnedListing>(
    "/listings/" + id + "/images/" + imageId, { method: "DELETE" },
  ),
};
