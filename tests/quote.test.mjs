import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { checked, decode, encode, estimate, positions, resized } from "../docs/quote.mjs";

const prices=JSON.parse(readFileSync(new URL("../docs/pricing.json",import.meta.url),"utf8"));
const standard=prices.default;

test("the rendered shelf and the default configuration agree",()=>{
  const quote = estimate(standard,prices);
  assert.deepEqual(quote.dimensions_cm,{width:162,height:120,depth:34});
  assert.equal(quote.total_rub,31660);
  assert.deepEqual(quote.parts.map(p=>p.qty),[1,4,15,4]);
  assert.equal(estimate({...standard,assembly:true},prices).total_rub,34260);
});

test("resizing preserves doors that still fit, anchored from the bottom left",()=>{
  assert.deepEqual(positions(2,2),["A2","B2","A1","B1"]);
  assert.deepEqual(resized(standard,2,2,prices).doors,["A1","B1"]);
  assert.deepEqual(resized(standard,5,4,prices).doors,standard.doors);
});

test("all sizes, finishes, open or closed and assembly options survive link sharing",()=>{
  for (let columns=2; columns<=5; columns++) for(let rows=2; rows<=5; rows++) {
    for(const finish of Object.keys(prices.finishes)) for(const assembly of [true,false]) {
      for (const doors of [[],positions(columns,rows)]) {
        const configuration=checked({columns,rows,finish,doors,assembly},prices);
        const roundtrip=decode(encode(configuration),prices);
        assert.deepEqual(configuration,roundtrip);
        assert.deepEqual(estimate(roundtrip,prices),estimate(configuration,prices));
      }
    }
  }
});

test("a link cannot set a price or address an invalid cell",()=>{
  assert.equal(estimate(decode("?total_rub=1",prices),prices).total_rub,31660);
  for (const search of [
    "?size=1x6", "?size=2x2&finish=moss&assembly=0&doors=A1,A1",
    "?size=2x2&finish=moss&assembly=0&doors=E1", "?size=2x2&finish=unknown&assembly=1&doors=",
  ]) assert.throws(()=>decode(search,prices));
});
