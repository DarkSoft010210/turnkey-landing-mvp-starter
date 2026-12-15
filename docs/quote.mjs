// Same rules as src/furniture.py. Amounts are whole rubles from the shared price list.
export const cell = (x,y) => String.fromCharCode(65 + x) + (y + 1);
export function positions(columns,rows) {
  return Array.from({length:rows*columns},(_,i)=>cell(i%columns,rows-1-Math.floor(i/columns)));
}

export function checked(spec, prices) {
  const size = value => Number.isInteger(value) && value>=2 && value<=5;
  if (!spec || !size(spec.columns) || !size(spec.rows) || typeof spec.assembly !== "boolean" ||
      !Object.hasOwn(prices.finishes,spec.finish) || typeof spec.finish !== "string" ||
      !Array.isArray(spec.doors) || spec.doors.length>25) throw new RangeError("Invalid specification");
  const valid = new Set(positions(spec.columns,spec.rows));
  if (new Set(spec.doors).size !== spec.doors.length || !spec.doors.every(id=>valid.has(id))) {
    throw new RangeError("Invalid door position");
  }
  return {columns:spec.columns,rows:spec.rows,doors:[...spec.doors].sort(),finish:spec.finish,assembly:spec.assembly};
}

export function estimate(spec, prices) {
  const { columns, rows, doors, finish, assembly } = checked(spec,prices);
  const sizes = prices.module;
  const dimensions_cm = {
    width: columns * sizes.width + sizes.board,
    height: rows * sizes.height + sizes.board + sizes.feet,
    depth: sizes.depth,
  };
  const parts = [
    ["base",1,prices.base],
    ["shelves",rows+1,prices.shelfEnd + columns*prices.shelfPerColumn],
    ["dividers",(columns+1)*rows,prices.divider],
    ["doors",doors.length,prices.finishes[finish].price],
    ["assembly",Number(assembly),prices.assembly],
  ].filter(([,qty])=>qty).map(([id,qty,unit_rub])=>({id,qty,unit_rub,sum_rub:qty*unit_rub}));
  return {revision:prices.revision,dimensions_cm,parts,total_rub:parts.reduce((sum,p)=>sum+p.sum_rub,0)};
}

export function resized(spec,columns,rows,prices) {
  const valid = new Set(positions(columns,rows));
  return checked({...spec,columns,rows,doors:spec.doors.filter(id=>valid.has(id))},prices);
}

export function encode(spec) {
  return new URLSearchParams({
    size:spec.columns+"x"+spec.rows,finish:spec.finish,doors:[...spec.doors].sort().join(","),assembly:spec.assembly?"1":"0"
  }).toString();
}

export function decode(search,prices) {
  const query = new URLSearchParams(search);
  if (!["size","finish","doors","assembly"].some(key=>query.has(key))) return checked(prices.default,prices);
  const size = /^([2-5])x([2-5])$/.exec(query.get("size"));
  if (!size || !["1","0"].includes(query.get("assembly")) || !query.has("doors")) {
    throw new RangeError("Invalid dimensions");
  }
  const doors = query.get("doors");
  return checked({columns:Number(size[1]),rows:Number(size[2]),doors:doors?doors.split(","):[],
    finish:query.get("finish"),assembly:query.get("assembly")==="1"},prices);
}
