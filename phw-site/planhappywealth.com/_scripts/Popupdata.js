
document.getElementById('U_Mobile').addEventListener('input', function (event) {
    let input = event.target.value;

    // Remove non-numeric characters
    input = input.replace(/\D/g, '');

    // Ensure the input is exactly 10 digits
    if (input.length > 10) {
        input = input.slice(0, 10);
    }

    // Update the input value
    event.target.value = input;
});

$("#popup-design1-link2").click(function () {   
    var U_Name = $("#U_Name").val();
    var U_Emailid = $("#U_Email").val();
    var U_Mobileno = $("#U_Mobile").val();
    var mobilelength= U_Mobileno.length;
    if (U_Name != null && U_Name != "") {
        if (U_Emailid != null && U_Emailid != "") {
            if (U_Mobileno != null && U_Mobileno != "") {
                if (mobilelength == 10) {
                    $.ajax({
                        cache: false,
                        type: "POST",
                        url: "/Popup/LeadData",
                        //data: { Title: $.trim($("#Title").val()), Html_body12333: export_content, Html_body123335: text.html().replace(/\s+/g, " ") },
                        data: { _Name: U_Name, _Emailid: U_Emailid, _Mobileno: U_Mobileno },
                        dataType: "json",
                        beforeSend: function () {
                            $(".Lodingmodal").show();
                        },
                        success: function (result1) {
                            // There is no problem with the validation
                            if (result1.success == "success") {                                
                                $(".Lodingmodal").hide();
                                $('#custompopup1').modal('hide');
                                alert("Thank You For Submitting Your Information.");
                                /* window.location.href = "../../Popup/AddContent/" + newid;*/
                            }
                        },
                        error: function (xhr) {
                            alert(xhr.responseText);
                            alert("Critical Error!. Failed to call the server.");
                        }
                    });
                }
                else {
                    alert("Please Enter Valid Mobile Number.");
                }

            }
            else {
                alert("Please Enter Mobile Number.");
               
            }
        }
        else {
            alert("Please Enter Emailid.");
           
        }
    }
    else {
        alert("Please Enter Name.");
       
    }
   
  
});
