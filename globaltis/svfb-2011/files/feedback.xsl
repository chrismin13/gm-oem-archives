<?xml version="1.0"?>
<xsl:stylesheet version="1.0"
   xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
<xsl:output method="html"/>

<xsl:template match="Feedback">
      	  <xsl:apply-templates select="*[self::FeedbackBody]|*[self::FeedbackHeader]"/>		
</xsl:template>
	 
<xsl:template match="FeedbackHeader">
     <table border="0">
		    <tr>
			 <td>
			   <xsl:apply-templates select="//FeedbackHeader/FeedbackType"/>
			 </td>
			</tr>
		    <tr>
			  <td>	
			   <xsl:apply-templates select="*[self::FeedbackForm]|*[self::FeedbackProcessing]|*[self::Settings]"/>
			 </td>
		  	</tr>
	</table>
	<hr/>						
</xsl:template> 

<xsl:template match="//FeedbackHeader/FeedbackType">
    <h2><xsl:apply-templates select="*[self::FeedbackContext]|*[self::Label]"/></h2>
    <input type="hidden">
	<xsl:attribute name="name">
				<xsl:value-of select="@Name"/>
    </xsl:attribute>
   <xsl:attribute name="value">
				<xsl:value-of select="@FeedbackTypeID"/>
    </xsl:attribute>
 </input>
</xsl:template>

<xsl:template match="FeedbackContext"/>

<xsl:template match="FeedbackForm">
 <input type="hidden">
	<xsl:attribute name="name">
				<xsl:value-of select="@Name_0"/>
    </xsl:attribute>
   <xsl:attribute name="value">
				<xsl:value-of select="@Locale"/>
    </xsl:attribute>
 </input>
 <input type="hidden">
	<xsl:attribute name="name">
				<xsl:value-of select="@Name_1"/>
    </xsl:attribute>
   <xsl:attribute name="value">
				<xsl:value-of select="@Version"/>
    </xsl:attribute>
 </input>
 <input type="hidden">
	<xsl:attribute name="name">
				<xsl:value-of select="@Name_2"/>
    </xsl:attribute>
   <xsl:attribute name="value">
				<xsl:value-of select="@Date"/>
    </xsl:attribute>
 </input>


</xsl:template>

<xsl:template match="FeedbackProcessing">
	<input type="hidden">
	<xsl:attribute name="name">
				<xsl:value-of select="@Name"/>
    </xsl:attribute>
   <xsl:attribute name="value">
				<xsl:value-of select="@EMail"/>
    </xsl:attribute>
 </input>
</xsl:template>

<xsl:template match="Settings">
   <table cellPadding="0" border="0" bgcolor="#d3d3d3">
	 <tr>
	  <td>
	  <xsl:apply-templates select="*[self::Label]"/>
      <xsl:apply-templates select="*[self::Group]"/>
		</td>
	 </tr>	
  </table> 
</xsl:template>

<xsl:template match="Group">
 <table cellPadding="0" border="0"> 
 <tr>
	 <td>
	   <xsl:apply-templates select="*[self::Setting]"/>
	 </td>	
 </tr>		
 </table>	
</xsl:template>
 

<xsl:template match="Setting">
 <xsl:if test="contains(current()/@ItemID,'ModuleVersion')">
    <xsl:text disable-output-escaping="yes">&lt;/td&gt;&lt;td&gt;&lt;table cellPadding=&quot;0&quot; border=&quot;0&quot; &gt;</xsl:text>
 </xsl:if>
 <xsl:if test="(contains(current()/@ItemID,'ModuleVersion') or contains(current()/@ItemID,'DatabaseVersion'))">
    <xsl:text disable-output-escaping="yes">&lt;tr&gt;&lt;td&gt;</xsl:text>
 </xsl:if>
 <xsl:if test="not(current()/@Value='')"> 
  <input type="text" readonly="readonly" style="background-color: #d3d3d3;">
	<xsl:attribute name="name">
			<xsl:value-of select="@ItemID"/>
    </xsl:attribute>
   <xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
    </xsl:attribute>
    <xsl:attribute name="size">
    		<xsl:value-of select="string-length(@Value)" />    		
    </xsl:attribute>
 </input>
 </xsl:if>
 <xsl:if test="current()/@Value=''"> 
  <input type="hidden" readonly="readonly" style="background-color: #d3d3d3;">
	<xsl:attribute name="name">
			<xsl:value-of select="@ItemID"/>
    </xsl:attribute>
   <xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
    </xsl:attribute>
    <xsl:attribute name="size">
    		<xsl:value-of select="string-length(@Value)" />    		
    </xsl:attribute>
 </input>
 </xsl:if>
 <xsl:if test="(contains(current()/@ItemID,'DatabaseVersion') or contains(current()/@ItemID,'ModuleVersion'))">
    <xsl:text disable-output-escaping="yes">&lt;/td&gt;&lt;/tr&gt;</xsl:text>
 </xsl:if> 
 <xsl:if test="contains(current()/@ItemID,'DatabaseVersion')">
    <xsl:text disable-output-escaping="yes">&lt;/table&gt;</xsl:text>
 </xsl:if>
</xsl:template>

<xsl:template match="FeedbackBody">
         <table border="0">
					<tr>
					    <td>		     
              <xsl:apply-templates select="*[self::FeedbackElement]|*[self::HTMLObject]|*[self::FeedbackGroup]"/>
						</td>					
					</tr>
				</table>
</xsl:template>

<xsl:template match="FeedbackGroup">
  <h3>
	<xsl:apply-templates select="*[self::Label]"/>
	 
	</h3> 
    <p>
	<xsl:apply-templates select="*[self::HTMLObject]"/>
	 
	</p> 
    <table>
	<tr> 
	 <td>	
	  <xsl:apply-templates select="*[self::FeedbackElement]"/>
	 </td>	
	</tr>	
  </table>		 	 			
</xsl:template>

<xsl:template match="//FeedbackBody/FeedbackElement">
 <table cellPadding="0" border="0">
 <xsl:if test="Label">
   <tr>	
	 	<td>
		  <xsl:apply-templates select="*[self::Label]"/>
		</td>         
  </tr> 
 </xsl:if>
  <tr>	
	 <td>
	  <xsl:apply-templates select="*[self::SelectionObject]|*[self::TextObject]|*[self::TextAreaObject]|*[self::CheckBoxObject]|*[self::RadioBoxObject]"/>
	 </td>
	</tr> 	
 </table>	  	   	
</xsl:template>

<xsl:template match="//FeedbackGroup/FeedbackElement">
    <tr>
		<xsl:if test="Label">		
  	  <td>
	     <xsl:apply-templates select="*[self::Label]"/>
	    </td>
		</xsl:if>	 
	   <td>
  	 <xsl:apply-templates select="*[self::SelectionObject]|*[self::TextObject]|*[self::TextAreaObject]|*[self::CheckBoxObject]|*[self::RadioBoxObject]"/>
	 </td>
	</tr>  	   	
</xsl:template> 						

<xsl:template match="HTMLObject">
    <xsl:value-of select="comment()" disable-output-escaping="yes"/>
</xsl:template>

<xsl:template match="SelectionObject">
     <select>     	
     	<xsl:attribute name="name">
			<xsl:value-of select="@Name"/>
     	</xsl:attribute>	
		 	 <option> </option>
		<xsl:for-each select="Option">
		    <option>		    
		      <xsl:attribute name="ID">
			     <xsl:value-of select="@ID"/>
     	      </xsl:attribute>	      
              <xsl:if test="@ValueOptionSelected != ''">     	      
		   		  <xsl:attribute name="selected">
				  	  <xsl:value-of select="selected"/>
	        	  </xsl:attribute>    
        	  </xsl:if>      	      
		      <xsl:for-each select="Label">
		         <xsl:attribute name="xml">
			       <xsl:value-of select="@Xml"/>
     	         </xsl:attribute>
	   		       <xsl:value-of select="@Label[1]"/>		   		       	  
     		  </xsl:for-each>												   
			  </option>													
		</xsl:for-each>	 
	    
	</select>	
</xsl:template>	

<xsl:template match="TextObject">
   <input type="input">
	 <xsl:attribute name="name">
				<xsl:value-of select="@Name"/>
     </xsl:attribute>
  	 <xsl:attribute name="size">
				<xsl:value-of select="@Columns"/>
     </xsl:attribute>
    <xsl:attribute name="value">
		<xsl:value-of select="@Value"/>
    </xsl:attribute>
	</input>	 									
</xsl:template>

<xsl:template match="TextAreaObject">
	<textarea>
	<xsl:attribute name="name">
		    <xsl:value-of select="@Name"/>
    </xsl:attribute>
    <xsl:attribute name="rows">
			<xsl:value-of select="@Rows"/>
    </xsl:attribute>
    <xsl:attribute name="cols">
		<xsl:value-of select="@Columns"/>
    </xsl:attribute>
    <xsl:if test="@ValueText != ''">     	      
		<xsl:value-of select="@ValueText"/>
    </xsl:if>      	
   </textarea>
</xsl:template>

<xsl:template match="CheckBoxObject">
	<input type="checkbox">
   		<xsl:attribute name="name">
			<xsl:value-of select="@Name"/>
     	</xsl:attribute>
   		<xsl:attribute name="id">
			<xsl:value-of select="@ID"/>
     	</xsl:attribute>
   		<xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
     	</xsl:attribute>
     	<xsl:if test="@CheckedEnabled = 'on'">     	      
			<xsl:attribute name="checked">
				<xsl:value-of select="checked"/>
	    	</xsl:attribute>    
     	</xsl:if>      	  
    </input>
</xsl:template>

<xsl:template match="RadioBoxObject">
	<input type="radio">
    	<xsl:attribute name="name">
    		<xsl:value-of select="@Name"/>
     	</xsl:attribute>
   		<xsl:attribute name="id">
			<xsl:value-of select="@ID"/>
     	</xsl:attribute>
   		<xsl:attribute name="value">
			<xsl:value-of select="@Value"/>
     	</xsl:attribute>
     	<xsl:if test="@RadioEnabled = 'on'">     	      
			<xsl:attribute name="checked">
				<xsl:value-of select="checked"/>
	    	</xsl:attribute>    
     	</xsl:if>    
    </input>
</xsl:template> 


<xsl:template match="Label">
 <xsl:choose>
	<xsl:when test="@Bold='true'">
				<b>												
    		 <xsl:value-of select="@Label"/>
       </b> 
  </xsl:when>
  <xsl:otherwise>
   		 <xsl:value-of select="@Label"/>
  </xsl:otherwise>
</xsl:choose>	
</xsl:template>

</xsl:stylesheet>
