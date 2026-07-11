const button=document.getElementById('find-tabs-btn')
button.addEventListener("click",function(){
    chrome.tabs.query({audible=true}, function(tabs) {
    // tabs is an array of all open tabs
    console.log(tabs);
});
})
