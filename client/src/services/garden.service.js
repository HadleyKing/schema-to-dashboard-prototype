import api from "./api";


export const loadGarden = async () => {
  try {
    const [roses, amendments, diseases] = await Promise.all([
      api.get("/roses/"),
      api.get("/amendments/"),
      api.get("/diseases/"),
    ]);
    return {
      roses: roses.data,
      amendments: amendments.data,
      diseases: diseases.data,
      source: "Live API",
    };
  } catch {
    const response = await fetch(new URL("rose-garden.json", document.baseURI));
    if (!response.ok) {
      throw new Error("Rose garden data is unavailable");
    }
    return { ...(await response.json()), source: "Published snapshot" };
  }
};
