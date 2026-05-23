const fetch = require('node-fetch');
(async ()=>{
  const res = await fetch('http://127.0.0.1:8000/predict',{
    method:'POST',
    headers:{'Content-Type':'application/json','X-API-KEY':'dev-key-123'},
    body: JSON.stringify({features: new Array(43).fill(0), model:'xgboost', threshold:0.5})
  });
  const json = await res.json();
  console.log(json);
})();