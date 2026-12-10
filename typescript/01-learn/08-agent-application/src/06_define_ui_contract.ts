import { z } from "zod";

import { componentList } from "./ui.js";

console.log(JSON.stringify(z.toJSONSchema(componentList), null, 2));
